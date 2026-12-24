import AppKit

private let mint = NSColor(srgbRed: 0.35, green: 0.88, blue: 0.76, alpha: 1)
private let muted = NSColor(white: 0.7, alpha: 1)
private let foreground = NSColor(white: 0.96, alpha: 1)

extension Phase {
    var color: NSColor {
        switch self {
        case .approval: .systemRed
        case .input, .requested, .failed, .stopped, .unknown, .stalled: .systemOrange
        case .working: mint
        case .done: NSColor(srgbRed: 0.63, green: 0.73, blue: 0.88, alpha: 1)
        case .stale: muted
        }
    }
}

@MainActor private func label(_ title: String, _ size: CGFloat, _ color: NSColor, bold: Bool = false) -> NSTextField {
    let view = NSTextField(labelWithString: title)
    view.textColor = color
    view.font = .systemFont(ofSize: size, weight: bold ? .semibold : .regular)
    view.lineBreakMode = .byTruncatingTail
    view.maximumNumberOfLines = 1
    return view
}

// A whole header or row is one click target, even over its labels.
private class ListButton: NSButton {
    init(width: CGFloat, height: CGFloat) {
        super.init(frame: NSRect(x: 0, y: 0, width: width, height: height))
        title = ""
        isBordered = false
        wantsLayer = true
        layer?.cornerRadius = 7
        addTrackingArea(NSTrackingArea(rect: bounds, options: [.activeAlways, .mouseEnteredAndExited], owner: self))
    }
    required init?(coder: NSCoder) { nil }
    override func hitTest(_ point: NSPoint) -> NSView? { frame.contains(point) ? self : nil }
    override func acceptsFirstMouse(for event: NSEvent?) -> Bool { true }
    override func mouseEntered(with event: NSEvent) {
        if isEnabled { layer?.backgroundColor = NSColor.white.withAlphaComponent(0.07).cgColor }
    }
    override func mouseExited(with event: NSEvent) { layer?.backgroundColor = nil }
}

private final class ProjectButton: ListButton {
    let projectID: String
    init(group: ProjectGroup, width: CGFloat, folded: Bool, waiting: Int) {
        let displayName = group.displayName
        projectID = group.project.id
        super.init(width: width, height: 32)
        let arrow = NSImageView(frame: NSRect(x: 7, y: 10, width: 11, height: 11))
        arrow.image = NSImage(systemSymbolName: folded ? "chevron.right" : "chevron.down", accessibilityDescription: nil)
        arrow.contentTintColor = muted
        addSubview(arrow)
        let folder = NSImageView(frame: NSRect(x: 25, y: 7, width: 17, height: 17))
        folder.image = NSImage(systemSymbolName: group.project == .unassigned ? "tray" : "folder.fill",
                               accessibilityDescription: nil)
        folder.contentTintColor = mint
        addSubview(folder)
        let name = label(displayName, 13.5, foreground, bold: true)
        name.frame = NSRect(x: 50, y: 7, width: width - (waiting > 0 ? 190 : 96), height: 18)
        addSubview(name)
        let count = group.rows.count
        let prompt = waiting > 0 ? "\(waiting) 待处理" : ""
        if waiting > 0 {
            let badge = label(prompt, 11.5, group.rows.first?.phase.color ?? .systemOrange, bold: true)
            badge.alignment = .right
            badge.frame = NSRect(x: width - 126, y: 8, width: 85, height: 16)
            addSubview(badge)
        }
        let stats = label("\(count)", 11.5, muted, bold: true)
        stats.alignment = .right
        stats.frame = NSRect(x: width - 40, y: 8, width: 28, height: 16)
        addSubview(stats)
        toolTip = (folded ? "展开 " : "收起 ") + displayName
        setAccessibilityLabel("\(displayName)，\(count) 个活跃会话，\(folded ? "已收起" : "已展开") \(prompt)")
    }
    required init?(coder: NSCoder) { nil }
}

private final class RowButton: ListButton {
    private(set) var session: Session
    private let dot = label("●", 8, muted)
    private let name = label("", 12.5, foreground)
    private let info = label("", 10.5, muted)
    private let phase = label("", 11, muted, bold: true)
    private let grouped: Bool

    init(session: Session, width: CGFloat, grouped: Bool) {
        self.session = session
        self.grouped = grouped
        super.init(width: width, height: 41)
        let left: CGFloat = grouped ? 50 : 15
        name.frame = NSRect(x: left, y: 3, width: width - left - 98, height: 17)
        info.frame = NSRect(x: left, y: 21, width: width - left - 28, height: 15)
        phase.alignment = .right
        phase.frame = NSRect(x: width - 76, y: 4, width: 64, height: 16)
        for item in [dot, name, info, phase] { addSubview(item) }
        configure()
    }

    func update(_ row: Session) {
        let old = session
        session = row
        if old.id != row.id || old.source != row.source || old.phase != row.phase ||
            old.title != row.title || old.detail != row.detail || old.project != row.project {
            configure()
        }
    }

    private func configure() {
        dot.textColor = session.phase.color
        name.stringValue = session.title
        phase.stringValue = session.phase.title
        phase.textColor = session.phase.color
        dot.frame = NSRect(x: phase.frame.maxX - ceil(phase.intrinsicContentSize.width) - 17,
                           y: 5, width: 10, height: 14)
        setAccessibilityLabel("\(session.source.rawValue) \(session.title)，\(session.phase.title)")
        toolTip = session.project.name + "\n" + session.title + (session.detail.isEmpty ? "" : "\n" + session.detail)
        isEnabled = session.source == .codex ? UUID(uuidString: session.id) != nil : (Int32(session.id) ?? 0) > 0
    }

    required init?(coder: NSCoder) { nil }

    func updateAge(_ now: Int64) {
        let age = max(0, now - session.updated / 1000)
        let text = session.updated == 0 ? "" : age < 60 ? "刚刚" :
            age < 3600 ? "\(age / 60) 分钟前" : "\(age / 3600) 小时前"
        var parts = [session.source.rawValue]
        if !grouped { parts.append(session.project.name) }
        if !text.isEmpty { parts.append(text) }
        if !session.detail.isEmpty { parts.append(session.detail) }
        let line = parts.joined(separator: "  ·  ")
        if info.stringValue != line { info.stringValue = line }
    }
}

private final class Header: NSView {
    override func mouseDown(with event: NSEvent) { window?.performDrag(with: event) }
    override func acceptsFirstMouse(for event: NSEvent?) -> Bool { true }
}

final class Panel: NSPanel {
    private let width: CGFloat = 372
    private var sessions = ActiveSessions([])
    private var grouped = true
    private var folded = Set<String>()
    private var layout: [Section] = []

    private struct Section: Equatable {
        let project: Project
        let count: Int
        let folded: Bool
        let prompt: Phase?
        let waiting: Int
    }
    private struct Alert: Hashable {
        let project, source, id, phase: String
        let turn: String?
        let request: Int64?
        init(_ row: Session) {
            project = row.project.id
            source = row.source.rawValue
            id = row.id
            phase = row.phase.rawValue
            turn = row.currentTurn
            request = row.phase == .requested ? row.updated : nil
        }
    }
    private var rendered = false
    private var buttons: [RowButton] = []
    private var scroller: NSScrollView?
    var openSession: ((Session) -> Void)?

    init() {
        super.init(contentRect: NSRect(x: 0, y: 0, width: 372, height: 140),
                   styleMask: [.borderless, .nonactivatingPanel],
                   backing: .buffered, defer: false)
        title = "ARIS Monitor"
        isReleasedWhenClosed = false
        isFloatingPanel = true
        hidesOnDeactivate = false
        isMovableByWindowBackground = true
        level = .floating
        collectionBehavior = [.canJoinAllSpaces, .fullScreenAuxiliary, .ignoresCycle]
        animationBehavior = .none
        isOpaque = false
        backgroundColor = .clear
        hasShadow = true
        appearance = NSAppearance(named: .darkAqua)
        if let screen = NSScreen.main?.visibleFrame {
            setFrameTopLeftPoint(NSPoint(x: screen.maxX - width - 18, y: screen.maxY - 16))
        }
    }

    @objc private func selectRow(_ sender: RowButton) { openSession?(sender.session) }
    @objc private func fold(_ sender: ProjectButton) {
        if !folded.insert(sender.projectID).inserted { folded.remove(sender.projectID) }
        render(sessions, grouped: grouped, force: true)
    }
    @objc private func actions(_ sender: NSButton) {
        menu?.popUp(positioning: nil, at: NSPoint(x: 0, y: sender.bounds.minY), in: sender)
    }
    @objc func hidePanel() { orderOut(nil) }

    private func symbol(_ icon: String, _ name: String, _ selector: Selector, x: CGFloat, in header: NSView) {
        let button = NSButton(image: NSImage(systemSymbolName: icon, accessibilityDescription: name)!,
                              target: self, action: selector)
        button.frame = NSRect(x: x, y: 8, width: 26, height: 26)
        button.isBordered = false
        button.contentTintColor = muted
        button.toolTip = name
        button.setAccessibilityLabel(name)
        header.addSubview(button)
    }

    func render(_ active: ActiveSessions, grouped: Bool = true, force: Bool = false) {
        let now = Int64(Date().timeIntervalSince1970)
        defer { for button in buttons { button.updateAge(now) } }
        let switching = grouped != self.grouped
        guard force || !rendered || switching || active != sessions else { return }

        let rows = active.rows
        let prior = Set(sessions.rows.filter(\.phase.needsResponse).map(Alert.init))
        let alerts = rows.filter { $0.phase.needsResponse && !prior.contains(Alert($0)) }
        folded.formIntersection(rows.map(\.project.id))
        for row in alerts { folded.remove(row.project.id) }
        let groups = grouped ? ProjectGroup.make(rows) : []
        let sections = groups.map { group in
            let closed = folded.contains(group.project.id)
            return Section(project: group.project, count: group.rows.count, folded: closed,
                           prompt: closed ? group.rows.first?.phase : nil,
                           waiting: closed ? group.rows.filter(\.phase.needsResponse).count : 0)
        }
        let shown = grouped ? groups.filter { !folded.contains($0.project.id) }.flatMap(\.rows) : rows
        let counts = active.counts
        let resetScroll = switching || !alerts.isEmpty
        if !force, rendered, !resetScroll, sections == layout, active.codexUnavailable == sessions.codexUnavailable,
           buttons.count == shown.count, counts == sessions.counts {
            for (button, row) in zip(buttons, shown) { button.update(row) }
            sessions = active
            return
        }
        let listHeight = rows.isEmpty ? 64 : CGFloat(41 * shown.count + 36 * groups.count) + 8
        let viewport = min(listHeight, max(160, (screen?.visibleFrame.height ?? 800) - 156), 492)
        let bottom: CGFloat = active.codexUnavailable || counts.requests > 0 ? 33 : 10
        let height: CGFloat = 45 + viewport + bottom
        let previous = frame
        let screenFrame = screen?.visibleFrame ?? NSScreen.main?.visibleFrame ?? previous
        let x = min(max(previous.minX, screenFrame.minX), screenFrame.maxX - width)
        let y = max(screenFrame.minY, min(previous.maxY, screenFrame.maxY) - height)
        let target = NSRect(x: x, y: y, width: width, height: height)
        if target != frame { setFrame(target, display: false) }
        let body = NSView(frame: NSRect(origin: .zero, size: target.size))
        body.wantsLayer = true
        body.layer?.backgroundColor = NSColor(srgbRed: 0.081, green: 0.099, blue: 0.127, alpha: 0.99).cgColor
        body.layer?.cornerRadius = 16
        body.layer?.cornerCurve = .continuous
        body.layer?.borderWidth = 1
        body.layer?.borderColor = NSColor.white.withAlphaComponent(0.14).cgColor
        let header = Header(frame: NSRect(x: 0, y: height - 43, width: width, height: 42))
        let mark = NSImageView(frame: NSRect(x: 16, y: 11, width: 21, height: 20))
        mark.image = NSImage(systemSymbolName: "waveform.path.ecg", accessibilityDescription: nil)
        mark.contentTintColor = counts.approvals > 0 ? .systemRed : counts.attention > 0 ? .systemOrange : mint
        header.addSubview(mark)
        let title = label("ARIS", 14, foreground, bold: true)
        title.frame = NSRect(x: 43, y: 12, width: 44, height: 18)
        header.addSubview(title)
        let detail = grouped ? "\(counts.projects) 个项目   ·   \(rows.count) 个活跃会话" :
            "\(counts.working) 运行中   ·   \(counts.attention) 待处理"
        let info = label(detail, 11.5, muted)
        info.frame = NSRect(x: 92, y: 12, width: width - 168, height: 17)
        header.addSubview(info)
        symbol("ellipsis", "更多选项", #selector(actions(_:)), x: width - 64, in: header)
        symbol("xmark", "收起到菜单栏", #selector(hidePanel), x: width - 36, in: header)
        body.addSubview(header)
        let line = NSBox(frame: NSRect(x: 16, y: height - 45, width: width - 32, height: 1))
        line.boxType = .separator
        body.addSubview(line)

        buttons.removeAll(keepingCapacity: true)
        let list = NSView(frame: NSRect(x: 0, y: 0, width: width - 16, height: listHeight))
        var top = listHeight - 4
        var reveal: CGFloat?
        func add(_ row: Session) {
            let button = RowButton(session: row, width: list.bounds.width, grouped: grouped)
            top -= 41
            if row == alerts.first { reveal = top }
            button.frame.origin.y = top
            button.target = self
            button.action = #selector(selectRow(_:))
            list.addSubview(button)
            buttons.append(button)
        }
        if rows.isEmpty {
            let empty = label(active.codexUnavailable ? "暂时无法获取会话" : "暂无活跃会话", 13, muted)
            empty.frame = NSRect(x: 0, y: 20, width: list.bounds.width, height: 18)
            empty.alignment = .center
            list.addSubview(empty)
        } else if grouped {
            for (group, section) in zip(groups, sections) {
                let heading = ProjectButton(group: group, width: list.bounds.width, folded: section.folded, waiting: section.waiting)
                top -= 36
                heading.frame.origin.y = top + 2
                heading.target = self
                heading.action = #selector(fold(_:))
                list.addSubview(heading)
                if !section.folded {
                    let height = CGFloat(group.rows.count * 41)
                    let guide = NSView(frame: NSRect(x: 33, y: top - height + 5, width: 1, height: height - 8))
                    guide.wantsLayer = true
                    guide.layer?.backgroundColor = NSColor.white.withAlphaComponent(0.14).cgColor
                    list.addSubview(guide)
                    for row in group.rows { add(row) }
                }
            }
        } else {
            for row in rows { add(row) }
        }
        let offset = scroller.map { $0.documentVisibleRect.maxY - ($0.documentView?.frame.height ?? 0) } ?? 0
        let scroll = NSScrollView(frame: NSRect(x: 8, y: bottom, width: width - 16, height: viewport))
        scroll.drawsBackground = false
        scroll.hasVerticalScroller = listHeight > viewport
        scroll.scrollerStyle = .overlay
        scroll.documentView = list
        let limit = listHeight - viewport
        var position = resetScroll ? limit : limit + offset
        if let reveal, reveal < limit { position = reveal + (grouped ? 81 : 45) - viewport }
        scroll.contentView.scroll(to: NSPoint(x: 0, y: min(limit, max(0, position))))
        scroller = scroll
        body.addSubview(scroll)
        if bottom > 10 {
            let footer = label(active.codexUnavailable ? "Codex 状态暂不可用，正在重试" : "授权请求可能已自动处理，点开会话核对", 10.5, muted)
            footer.frame = NSRect(x: 18, y: 9, width: width - 36, height: 15)
            body.addSubview(footer)
        }
        contentView = body
        invalidateShadow()
        self.grouped = grouped
        sessions = active
        layout = sections
        rendered = true
    }
}
