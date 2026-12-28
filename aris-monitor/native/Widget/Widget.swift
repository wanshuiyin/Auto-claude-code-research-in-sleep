import WidgetKit
import SwiftUI

struct Entry: TimelineEntry {
    let date: Date
    let snapshot: Snapshot?

    static var demo: Entry {
        let now = Date()
        return Entry(date: now, snapshot: Snapshot(counts: Summary(working: 2, attention: 1, approvals: 1,
                                                                  codex: 2, claude: 1, projects: 2), date: now, online: true))
    }
}

struct Provider: TimelineProvider {
    func placeholder(in context: Context) -> Entry { .demo }

    func getSnapshot(in context: Context, completion: @escaping (Entry) -> Void) {
        completion(context.isPreview ? .demo : Entry(date: .now, snapshot: Snapshot.read()))
    }

    func getTimeline(in context: Context, completion: @escaping (Timeline<Entry>) -> Void) {
        let now = Date()
        let snapshot = Snapshot.read()
        var entries = [Entry(date: now, snapshot: snapshot)]
        if let snapshot, snapshot.online {
            let expiry = snapshot.date.addingTimeInterval(30 * 60)
            if expiry > now { entries.append(Entry(date: expiry, snapshot: snapshot)) }
        }
        completion(Timeline(entries: entries, policy: .after(now.addingTimeInterval(15 * 60))))
    }
}

struct SummaryView: View {
    @Environment(\.widgetFamily) var family
    let entry: Entry

    var body: some View {
        SummaryContent(entry: entry, wide: family == .systemMedium)
            .containerBackground(for: .widget) { SummaryContent.background }
            .widgetURL(URL(string: "arismonitor://show"))
    }
}

struct SummaryContent: View {
    let entry: Entry
    let wide: Bool
    private let mint = Color(red: 0.34, green: 0.88, blue: 0.76)
    static var background: LinearGradient {
        LinearGradient(colors: [Color(red: 0.12, green: 0.16, blue: 0.20),
                                Color(red: 0.06, green: 0.08, blue: 0.11)],
                       startPoint: .topLeading, endPoint: .bottomTrailing)
    }

    var body: some View {
        VStack(alignment: .leading, spacing: 0) {
            HStack(spacing: 6) {
                Image(systemName: "waveform.path.ecg").foregroundStyle(mint)
                Text("ARIS").font(.system(size: 14, weight: .bold, design: .rounded))
                Spacer()
                if let snapshot = entry.snapshot {
                    Text(snapshot.date, style: .time).font(.caption2.monospacedDigit())
                        .foregroundStyle(.white.opacity(0.72)).lineLimit(1).minimumScaleFactor(0.8)
                }
            }
            Spacer()
            if let snap = entry.snapshot, snap.online, entry.date.timeIntervalSince(snap.date) < 1800 {
                let s = snap.counts
                HStack(alignment: .center, spacing: 12) {
                    metric(s.working, "运行中", mint)
                    Spacer(minLength: 0)
                    if s.approvals > 0 && s.attention == s.approvals {
                        metric(s.approvals, "待批准", .red)
                    } else if s.requests > 0 && s.attention == s.requests {
                        metric(s.requests, "授权请求", .orange)
                    } else {
                        metric(s.attention, "待处理", s.approvals > 0 ? .red : .orange)
                    }
                    if wide {
                        Spacer(minLength: 0)
                        metric(s.projects, "活跃项目", .white)
                    }
                }
                Spacer()
                Text(wide ? "Codex  \(s.codex)     ·     Claude  \(s.claude)" : "\(s.projects) 个项目  ·  \(s.active) 个会话")
                    .lineLimit(1).minimumScaleFactor(0.75)
                    .font(.caption).foregroundStyle(.white.opacity(0.72))
            } else {
                Text(entry.snapshot?.online == true ? "数据已过期" : "监测未启动")
                    .font(.headline)
                Spacer()
                Label("打开面板", systemImage: "arrow.up.right").font(.caption).foregroundStyle(mint)
            }
        }
        .foregroundStyle(.white)
    }

    private func metric(_ number: Int, _ title: String, _ color: Color) -> some View {
        VStack(alignment: .leading, spacing: 3) {
            Text(number, format: .number)
                .font(.system(size: 32, weight: .semibold, design: .rounded).monospacedDigit())
                .foregroundStyle(number > 0 ? color : .white.opacity(0.56))
                .minimumScaleFactor(0.55).lineLimit(1)
            Text(title).font(.caption).foregroundStyle(.white.opacity(0.72))
        }
        .accessibilityElement(children: .combine)
    }
}

#if !RENDER_TEST
@main
struct ARISWidget: Widget {
    var body: some WidgetConfiguration {
        StaticConfiguration(kind: Snapshot.kind, provider: Provider()) { entry in
            SummaryView(entry: entry)
        }
        .configurationDisplayName("ARIS 会话概览")
        .description("查看活跃项目与会话数量，点击打开实时面板。")
        .supportedFamilies([.systemSmall, .systemMedium])
        .containerBackgroundRemovable(false)
    }
}
#endif
