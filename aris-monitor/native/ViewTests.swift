import AppKit
import SwiftUI
import WidgetKit

@main @MainActor struct ViewTests {
    static func main() throws {
        _ = NSApplication.shared
        let panel = Panel()
        let time = Int64(Date().timeIntervalSince1970) * 1000
        let studio = Project(id: "editor", name: "ARIS Monitor", order: 2)
        let maps = Project(id: "maps", name: "地图实验", order: 0)
        let notes = Project(id: "notes", name: "论文与笔记", order: 1)
        func sample(_ offset: Int64 = 0, response: Bool = false) -> ActiveSessions {
            let titles = ["检查构建与发布设置", "核对实验数据目录", "优化扫描器后台占用", "对比三组导航轨迹",
                          "整理文献与实验笔记", "不应显示的历史记录", "不应显示的失败任务", "不应显示的中断",
                          "不应显示的过期任务", "未知状态", "停滞会话"]
            let phases: [Phase] = [.approval, .requested, .working, response ? .input : .working,
                                   .working, .done, .failed, .stopped, .stale, .unknown, .stalled]
            return ActiveSessions(titles.enumerated().map { i, title in
                let claude = i == 2 || i == 4
                return Session(source: claude ? .claude : .codex,
                        id: claude ? "\(i+1000)" : String(format: "00000000-0000-4000-8000-%012d", i),
                        title: title, phase: phases[i], updated: time - Int64(i * 82000) + (i == 1 ? 0 : offset),
                        project: i == 0 || i == 2 ? studio : i == 1 || i == 3 ? maps : notes)
            })
        }
        func list() -> NSScrollView { panel.contentView!.subviews.compactMap { $0 as? NSScrollView }.first! }
        func buttons() -> [NSButton] { list().documentView!.subviews.compactMap { $0 as? NSButton } }
        func capture(_ name: String) throws {
            panel.displayIfNeeded()
            let body = panel.contentView!
            body.layoutSubtreeIfNeeded()
            let bitmap = body.bitmapImageRepForCachingDisplay(in: body.bounds)!
            body.cacheDisplay(in: body.bounds, to: bitmap)
            try save(bitmap, as: name)
        }
        panel.render(ActiveSessions([]))
        precondition(panel.level == .floating && panel.styleMask.contains(.nonactivatingPanel))
        precondition(buttons().isEmpty)
        try capture("empty")
        let demo = sample()
        panel.render(demo)
        let body = panel.contentView!
        let first = buttons()
        precondition(first.count == 8 && first[0].toolTip == "收起 ARIS Monitor")
        precondition(first[1].toolTip?.contains("检查构建") == true && first[2].toolTip?.contains("扫描器") == true)
        precondition(first[3].toolTip == "收起 地图实验")
        precondition(demo.counts.active == 5 && demo.counts.projects == 3 && demo.counts.done == 0)
        for n in 1...500 { panel.render(sample(Int64(n))) }
        precondition(panel.contentView === body && buttons()[1] === first[1])
        try capture("panel")
        var opened: Session?
        panel.openSession = { opened = $0 }
        buttons()[1].performClick(nil)
        precondition(opened?.updated == time + 500 && opened?.project == studio)
        buttons()[2].performClick(nil)
        precondition(opened?.source == .claude && opened?.id == "1002")
        buttons()[3].performClick(nil)
        precondition(buttons().count == 6 && buttons()[3].toolTip == "展开 地图实验")
        panel.render(sample(501))
        precondition(buttons().count == 6)
        try capture("folded")
        panel.render(sample(502, response: true))
        precondition(buttons().count == 8)
        panel.render(demo, grouped: false)
        precondition(buttons().count == 5 && buttons()[0].toolTip?.contains("检查构建") == true)
        try capture("flat")
        panel.render(demo, grouped: true)
        precondition(buttons().count == 8)
        let many = (0..<48).map { i in
            Session(source: .claude, id: String(2000+i), title: "持续运行的实验 \(i)", phase: .working,
                    updated: time, project: i < 24 ? maps : notes)
        }
        panel.render(ActiveSessions(many))
        precondition(list().hasVerticalScroller && buttons().count == 50)
        list().contentView.scroll(to: .zero)
        panel.render(ActiveSessions([demo.rows[0]] + many))
        precondition(list().documentVisibleRect.maxY >= list().documentView!.bounds.maxY - 1)
        let waiting = Session(source: .codex, id: "queue", title: "现有提醒", phase: .approval,
                              updated: time, project: maps)
        panel.render(ActiveSessions([waiting] + many))
        let fresh = Session(source: .codex, id: "new", title: "新的回复请求", phase: .input,
                            updated: time, project: notes)
        panel.render(ActiveSessions([waiting, fresh] + many))
        let target = buttons().first { $0.toolTip?.contains(fresh.title) == true }!
        precondition(list().documentVisibleRect.contains(target.frame))
        panel.render(ActiveSessions([demo.rows[2]]))
        precondition(buttons().count == 2 && !list().hasVerticalScroller)
        try capture("one")
        let entry = Entry(date: .now, snapshot: Snapshot(counts: demo.counts, date: .now, online: true))
        for wide in [false, true] {
            let view = SummaryContent(entry: entry, wide: wide)
                .padding(16).frame(width: wide ? 344 : 164, height: 164)
                .background(SummaryContent.background).clipShape(RoundedRectangle(cornerRadius: 27.88))
            let renderer = ImageRenderer(content: view)
            renderer.scale = 2
            let cg = renderer.cgImage!
            precondition(cg.height == 328 && cg.width == (wide ? 688 : 328))
            try save(NSBitmapImageRep(cgImage: cg), as: wide ? "medium" : "small")
        }
        print("PASS  active-only views · project fold and auto-reveal · flat list · 500 reuses · click targets · scroll · two widget sizes")
    }

    static func save(_ bitmap: NSBitmapImageRep, as name: String) throws {
        let url = URL(fileURLWithPath: "build/\(name).png")
        try bitmap.representation(using: .png, properties: [:])!.write(to: url)
    }
}
