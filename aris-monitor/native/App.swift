import AppKit
import WidgetKit

private let environment = ProcessInfo.processInfo.environment

private let root: URL = {
    if let path = environment["CLAUDE_FLOAT_HOME"], !path.isEmpty {
        return URL(fileURLWithPath: (path as NSString).expandingTildeInPath, isDirectory: true)
    }
    return FileManager.default.homeDirectoryForCurrentUser
}()

private let codexHome = environment["CODEX_HOME"].flatMap { value in
        value.isEmpty ? nil : URL(fileURLWithPath: (value as NSString).expandingTildeInPath, isDirectory: true)
    } ?? root.appendingPathComponent(".codex")

private func makeScanner() -> Scanner {
    let sql = Bundle.main.url(forResource: "Codex", withExtension: "sql")
        .flatMap { try? String(contentsOf: $0, encoding: .utf8) }
    return Scanner(home: root, codex: codexHome, sql: sql ?? "")
}

private func focusTerminal(_ pid: String) {
    guard let pid = Int32(pid), pid > 0, let script = Bundle.main.url(forResource: "focus-tty", withExtension: "sh")
    else { return }
    let ps = Process()
    let out = Pipe()
    ps.executableURL = URL(fileURLWithPath: "/bin/ps")
    ps.arguments = ["-o", "tty=", "-p", String(pid)]
    ps.standardOutput = out
    guard (try? ps.run()) != nil else { return }
    ps.waitUntilExit()
    guard ps.terminationStatus == 0,
          let data = try? out.fileHandleForReading.readToEnd(),
          let text = String(data: data, encoding: .utf8) else { return }
    let tty = text.trimmingCharacters(in: .whitespacesAndNewlines)
    guard !tty.isEmpty, tty != "??" else { return }
    let focus = Process()
    focus.executableURL = URL(fileURLWithPath: "/bin/bash")
    focus.arguments = [script.path, tty]
    var env = environment
    env["PATH"] = "/usr/bin:/bin:/usr/sbin:/sbin:/opt/homebrew/bin:/usr/local/bin"
    focus.environment = env
    focus.standardOutput = FileHandle.nullDevice
    try? focus.run()
    DispatchQueue.global().asyncAfter(deadline: .now() + 12) {
        if focus.isRunning { focus.terminate() }
    }
}

private actor Worker {
    let scanner = makeScanner()
    func scan(live: [String: LiveState]) -> [Session] {
        autoreleasepool { scanner.scan(now: Int64(Date().timeIntervalSince1970), live: live) }
    }
}

@main
@MainActor final class Monitor: NSObject, NSApplicationDelegate {
    private var item: NSStatusItem!
    private var panel: Panel?
    private var options = NSMenu()
    private var sessions = ActiveSessions([])
    private var grouped = !UserDefaults.standard.bool(forKey: "showFlatList")
    private var groupingButton: NSMenuItem!
    private var lastCounts: Summary?
    private var publisher = SnapshotPublisher()
    private let worker = Worker()
    private let live = LiveStatus(home: codexHome)
    private var scanning = false
    private var timer: Timer?
    private var showAtStart = !CommandLine.arguments.contains("--background")

    static func main() {
        let permissions = CommandLine.arguments.contains("--approval-check")
        let projects = CommandLine.arguments.contains("--projects")
        if permissions || projects || CommandLine.arguments.contains("--check") {
            let scanner = makeScanner()
            let monitor = LiveStatus(home: codexHome)
            var rows = scanner.scan(now: Int64(Date().timeIntervalSince1970))
            monitor.tick(rows)
            let timeout = Date().addingTimeInterval(3)
            while !monitor.ready && Date() < timeout {
                RunLoop.main.run(until: Date().addingTimeInterval(0.02))
            }
            if monitor.initialized {
                rows = scanner.scan(now: Int64(Date().timeIntervalSince1970), live: monitor.states)
            }
            if projects {
                let active = ActiveSessions(rows)
                let groups = ProjectGroup.make(active.rows)
                print("projects=\(active.counts.projects) active=\(active.rows.count) working=\(active.counts.working) waiting=\(active.counts.attention) unavailable=\(active.codexUnavailable ? 1 : 0)")
                for group in groups {
                    let name = group.displayName.components(separatedBy: .controlCharacters).joined(separator: " ")
                    let counts = Summary(rows: group.rows)
                    print("\(name)    Codex \(counts.codex)    Claude \(counts.claude)    待处理 \(counts.attention)")
                }
                monitor.stop()
                return
            }
            if permissions {
                let local = rows.filter { $0.source == .codex }
                let counts = Summary(rows: local)
                print("live=\(monitor.initialized && monitor.ready ? 1 : 0) approvals=\(counts.approvals) requests=\(counts.requests) input=\(local.filter { $0.phase == .input }.count)")
                monitor.stop()
                return
            }
            monitor.stop()
            let summary = Summary(rows: rows)
            print("working=\(summary.working) attention=\(summary.attention) approvals=\(summary.approvals) done=\(summary.done) stale=\(rows.filter { $0.phase == .stale }.count)")
            return
        }
        if CommandLine.arguments.contains("--widget-status") {
            WidgetCenter.shared.getCurrentConfigurations { result in
                switch result {
                case .success(let items):
                    print("configured=\(items.filter { $0.kind == Snapshot.kind }.count)")
                    exit(0)
                case .failure(let error):
                    print("WidgetKit: \(error.localizedDescription)")
                    exit(1)
                }
            }
            RunLoop.main.run(until: Date().addingTimeInterval(10))
            print("WidgetKit request timed out")
            exit(1)
        }
        let app = NSApplication.shared
        app.setActivationPolicy(.accessory)
        let monitor = Monitor()
        app.delegate = monitor
        withExtendedLifetime(monitor) { app.run() }
    }

    func applicationDidFinishLaunching(_ notification: Notification) {
        item = NSStatusBar.system.statusItem(withLength: NSStatusItem.variableLength)
        if let button = item.button {
            button.target = self
            button.action = #selector(statusClick)
            button.sendAction(on: [.leftMouseUp, .rightMouseUp])
            button.imagePosition = .imageLeading
            button.image = NSImage(systemSymbolName: "waveform.path.ecg", accessibilityDescription: "ARIS Monitor")
            button.font = .monospacedDigitSystemFont(ofSize: 12, weight: .medium)
            button.toolTip = "ARIS Monitor"
        }
        let toggle = options.addItem(withTitle: "显示或收起面板", action: #selector(togglePanel), keyEquivalent: "")
        toggle.target = self
        groupingButton = options.addItem(withTitle: "按项目分组", action: #selector(toggleGrouping), keyEquivalent: "")
        groupingButton.target = self
        groupingButton.state = grouped ? .on : .off
        options.addItem(withTitle: "立即刷新", action: #selector(refresh), keyEquivalent: "r").target = self
        options.addItem(withTitle: "Codex 授权提醒…", action: #selector(approvalInfo), keyEquivalent: "").target = self
        options.addItem(.separator())
        options.addItem(withTitle: "退出 ARIS Monitor", action: #selector(NSApplication.terminate(_:)), keyEquivalent: "q").target = NSApp
        NSWorkspace.shared.notificationCenter.addObserver(self, selector: #selector(refresh),
                                                         name: NSWorkspace.didWakeNotification, object: nil)
        NotificationCenter.default.addObserver(self, selector: #selector(reposition),
                                              name: NSApplication.didChangeScreenParametersNotification,
                                              object: nil)
        live.changed = { [weak self] in self?.refresh() }
        refresh()
        let poll = Timer(timeInterval: 2, target: self, selector: #selector(refresh), userInfo: nil, repeats: true)
        poll.fireDate = Date().addingTimeInterval(2)
        poll.tolerance = 0.2
        RunLoop.main.add(poll, forMode: .common)
        timer = poll
    }

    @objc private func refresh() {
        guard !scanning else { return }
        scanning = true
        Task(priority: .utility) {
            let states = live.states
            let rows = await worker.scan(live: states)
            live.tick(rows)
            scanning = false
            if states != live.states { refresh() } else { update(rows) }
        }
    }

    private func update(_ rows: [Session]) {
        sessions = ActiveSessions(rows)
        let counts = sessions.counts
        if counts != lastCounts, let button = item.button {
            let state = counts.approvals > 0 ? "exclamationmark.circle.fill" :
                counts.attention > 0 ? "exclamationmark.circle" : "waveform.path.ecg"
            button.image = NSImage(systemSymbolName: state, accessibilityDescription: "ARIS Monitor")
            button.contentTintColor = counts.approvals > 0 ? .systemRed : counts.attention > 0 ? .systemOrange : nil
            button.title = " \(counts.active)"
            button.toolTip = "ARIS  ·  \(counts.projects) 个项目，\(counts.working) 运行中，\(counts.attention) 待处理"
            lastCounts = counts
        }
        if showAtStart {
            showAtStart = false
            showPanel(refreshNow: false)
        } else if let panel, panel.isVisible {
            panel.render(sessions, grouped: grouped)
        }
        saveSummary(counts, online: true)
    }

    private func saveSummary(_ counts: Summary, online: Bool) {
        guard environment["CLAUDE_FLOAT_HOME"] == nil else { return }
        do {
            if try publisher.publish(counts, online: online, now: Date()) {
                WidgetCenter.shared.reloadTimelines(ofKind: Snapshot.kind)
            }
        } catch {
            NSLog("ARIS summary write failed: %@", error.localizedDescription)
        }
    }

    @objc private func approvalInfo() {
        let alert = NSAlert()
        alert.messageText = "Codex 授权提醒"
        let status = live.initialized ? "已连接本机共享服务。红色「待批准」表示服务正在等你决定。" :
            "当前未连接共享服务。独立桌面会话可通过钩子提醒。"
        alert.informativeText = status + "\n\n橙色「授权请求」表示最近请求过权限，可能已自动处理。点击对应会话查看。ARIS 不会批准或拒绝操作。\n\n在 Codex 的钩子设置或终端 /hooks 中检查并信任 ARISPermission。修改后请新开会话。"
        alert.addButton(withTitle: "知道了")
        alert.runModal()
    }

    @objc private func statusClick() {
        if NSApp.currentEvent?.type == .rightMouseUp || NSApp.currentEvent?.modifierFlags.contains(.control) == true {
            guard let button = item.button else { return }
            options.popUp(positioning: nil, at: NSPoint(x: 0, y: button.bounds.maxY), in: button)
        } else { togglePanel() }
    }

    @objc private func toggleGrouping() {
        grouped.toggle()
        UserDefaults.standard.set(!grouped, forKey: "showFlatList")
        groupingButton.state = grouped ? .on : .off
        if let panel, panel.isVisible { panel.render(sessions, grouped: grouped) }
    }

    @objc private func togglePanel() {
        if let panel, panel.isVisible { panel.hidePanel() }
        else { showPanel() }
    }

    private func showPanel(refreshNow: Bool = true) {
        guard item != nil else {
            showAtStart = true
            return
        }
        if panel == nil {
            let hud = Panel()
            hud.menu = options
            hud.openSession = { session in
                if session.source == .codex {
                    if let id = UUID(uuidString: session.id),
                       let url = URL(string: "codex://threads/" + id.uuidString.lowercased()) {
                        NSWorkspace.shared.open(url)
                    }
                } else {
                    DispatchQueue.global(qos: .userInitiated).async { focusTerminal(session.id) }
                }
            }
            panel = hud
        }
        panel?.render(sessions, grouped: grouped, force: panel?.screen == nil)
        panel?.orderFrontRegardless()
        if refreshNow { refresh() }
    }

    @objc private func reposition() {
        if let panel, panel.isVisible { panel.render(sessions, grouped: grouped, force: true) }
    }

    func application(_ application: NSApplication, open urls: [URL]) {
        if urls.contains(where: { $0.absoluteString == "arismonitor://show" }) { showPanel() }
    }

    func applicationShouldHandleReopen(_ sender: NSApplication, hasVisibleWindows flag: Bool) -> Bool {
        showPanel()
        return true
    }

    func applicationWillTerminate(_ notification: Notification) {
        timer?.invalidate()
        live.changed = nil
        live.stop()
        saveSummary(lastCounts ?? Summary(), online: false)
    }
}
