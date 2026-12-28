import Foundation
import SQLite3

struct Project: Equatable {
    let id: String
    let name: String
    var order = Int.max
    static let unassigned = Project(id: "none", name: "未分组")
}

extension Phase {
    var active: Bool {
        switch self {
        case .working, .approval, .requested, .input: true
        case .stalled, .failed, .stopped, .unknown, .done, .stale: false
        }
    }

    var needsResponse: Bool { active && self != .working }
}

// Keep the desktop's explicit membership separate from a folder match. Multiple
// projects may use the same folder, and some have more than one root.
private struct DesktopProjects: Decodable {
    struct Entry: Decodable {
        let name: String
        let rootPaths: [String]
    }
    struct Assignment: Decodable {
        let projectKind: String
        let projectId: String
    }

    var projects: [String: Entry]?
    var assignments: [String: Assignment]?
    var unassigned: Set<String>?
    var order: [String]?
    var pinned: [String]?
    var serverIDs: [String: [String: String]]?

    enum CodingKeys: String, CodingKey, CaseIterable {
        case projects = "local-projects"
        case assignments = "thread-project-assignments"
        case unassigned = "projectless-thread-ids"
        case order = "project-order"
        case pinned = "pinned-project-ids"
        case serverIDs = "app-server-project-id-by-legacy-project-id-by-host"
        static var selection: String { allCases.map { "'\($0.rawValue)'" }.joined(separator: ",") }
    }

    // Query only the indexed project settings. Do not attach the desktop store to the
    // turn scanner or keep a reader around while the app is saving preferences.
    static func read(_ url: URL) -> DesktopProjects? {
        let reader = SQLiteReader()
        guard let address = try? reader.urlForRead(url) else { return nil }
        var db, query: OpaquePointer?
        defer {
            sqlite3_finalize(query)
            sqlite3_close_v2(db)
            reader.cleanUp()
        }
        let sql = """
            SELECT key, value FROM settings WHERE scope = 'global'
              AND key IN (\(CodingKeys.selection))
            """
        let flags = SQLITE_OPEN_READONLY | SQLITE_OPEN_URI | SQLITE_OPEN_NOMUTEX
        guard sqlite3_open_v2(address, &db, flags, nil) == SQLITE_OK,
              sqlite3_db_readonly(db, "main") == 1,
              sqlite3_exec(db, "PRAGMA query_only=ON", nil, nil, nil) == SQLITE_OK,
              sqlite3_prepare_v2(db, sql, -1, &query, nil) == SQLITE_OK else { return nil }
        let decoder = JSONDecoder()
        var result = DesktopProjects()
        while true {
            switch sqlite3_step(query) {
            case SQLITE_DONE: return result
            case SQLITE_ROW:
                guard let key = sqlite3_column_text(query, 0),
                      let field = CodingKeys(rawValue: String(cString: key)),
                      let bytes = sqlite3_column_blob(query, 1) else { continue }
                let size = Int(sqlite3_column_bytes(query, 1))
                guard size > 0 && size <= 8 * 1024 * 1024 else { continue }
                let data = Data(bytes: bytes, count: size)
                switch field {
                case .projects: result.projects = try? decoder.decode([String: Entry].self, from: data)
                case .assignments: result.assignments = try? decoder.decode([String: Assignment].self, from: data)
                case .unassigned: result.unassigned = try? decoder.decode(Set<String>.self, from: data)
                case .order: result.order = try? decoder.decode([String].self, from: data)
                case .pinned: result.pinned = try? decoder.decode([String].self, from: data)
                case .serverIDs: result.serverIDs = try? decoder.decode([String: [String: String]].self, from: data)
                }
            default: return nil
            }
        }
    }
}

struct ProjectIndex {
    private var revision: [Stamp?] = []
    private var projects: [String: Project] = [:]
    private var assignments: [String: DesktopProjects.Assignment] = [:]
    private var unassigned = Set<String>()
    private var byRoot: [String: Project] = [:]
    private var byServerID: [String: Project] = [:]
    private var failedAt: Int64?

    mutating func refresh(home: URL, now: Int64) {
        let database = home.appendingPathComponent(".codex-global-state.sqlite")
        let legacy = home.appendingPathComponent(".codex-global-state.json")
        let main = Stamp(database)
        let stamps = [main, Stamp(URL(fileURLWithPath: database.path + "-wal")), main == nil ? Stamp(legacy) : nil]
        guard revision != stamps || failedAt != nil else { return }
        let settings: DesktopProjects
        if let main, main.regular {
            guard let snapshot = DesktopProjects.read(database) else {
                // A transient write lock should not move every row into a different group.
                if failedAt == nil { failedAt = now }
                if let failedAt, now - failedAt > 30 { self = ProjectIndex() }
                return
            }
            settings = snapshot
        } else if let file = stamps[2], file.regular, file.size <= 16 * 1024 * 1024,
                  let data = try? Data(contentsOf: legacy),
                  let version = try? JSONDecoder().decode(DesktopProjects.self, from: data) {
            settings = version
        } else {
            settings = DesktopProjects()
        }
        revision = stamps
        failedAt = nil
        assignments = settings.assignments ?? [:]
        unassigned = settings.unassigned ?? []
        projects.removeAll(keepingCapacity: true)
        byRoot.removeAll(keepingCapacity: true)
        let order = (settings.pinned ?? []) + (settings.order ?? [])
        let positions = Dictionary(order.enumerated().map { ($1, $0) }, uniquingKeysWith: min)
        for (key, entry) in settings.projects ?? [:] {
            let name = entry.name.trimmingCharacters(in: .whitespacesAndNewlines)
            guard !name.isEmpty else { continue }
            let project = Project(id: "codex:" + key, name: name, order: positions[key] ?? Int.max)
            projects[key] = project
            for root in entry.rootPaths where root.hasPrefix("/") && !root.contains("\0") && root != "/" {
                let path = (root as NSString).standardizingPath
                if let match = byRoot[path], match != project {
                    byRoot[path] = .unassigned // Ambiguous roots require an explicit assignment.
                } else { byRoot[path] = project }
            }
        }
        byServerID.removeAll(keepingCapacity: true)
        for map in (settings.serverIDs ?? [:]).values {
            for (key, id) in map {
                guard let project = projects[key] else { continue }
                byServerID["server:" + id] = project
            }
        }
    }

    func resolve(_ row: Session) -> Project {
        if row.source == .codex {
            if unassigned.contains(row.id) { return .unassigned }
            if let assignment = assignments[row.id], assignment.projectKind == "local",
               let project = projects[assignment.projectId] { return project }
            if row.project != .unassigned { return byServerID[row.project.id] ?? row.project }
        }
        guard row.directory.hasPrefix("/"), !row.directory.contains("\0") else { return .unassigned }
        let folder = (row.directory as NSString).standardizingPath
        guard folder != "/", folder != NSHomeDirectory() else { return .unassigned }
        var path = folder
        while !path.isEmpty && path != "/" {
            if let match = byRoot[path] {
                if match != .unassigned { return match }
                break
            }
            path = (path as NSString).deletingLastPathComponent
        }
        return Project(id: "folder:" + folder, name: (folder as NSString).lastPathComponent)
    }
}

struct ProjectGroup {
    let project: Project
    let rows: [Session]
    let displayName: String

    // The scanner already orders replies before work. Keep the same ordering
    // inside each group, without making project headers jump on every timestamp.
    static func make(_ active: [Session]) -> [ProjectGroup] {
        let groups = Dictionary(grouping: active, by: { $0.project.id })
        let names = Dictionary(grouping: groups.values.compactMap { $0.first?.project }, by: \.name)
        return groups.values.compactMap { rows -> ProjectGroup? in
            guard let project = rows.first?.project else { return nil }
            var display = project.name
            if let peers = names[display], peers.count > 1 {
                // Disambiguate from a stable folder id, never from the first session's changing cwd.
                func parent(_ p: Project) -> String {
                    guard p.id.hasPrefix("folder:") else { return "" }
                    let folder = String(p.id.dropFirst(7)) as NSString
                    return (folder.deletingLastPathComponent as NSString).lastPathComponent
                }
                let folder = parent(project)
                if !folder.isEmpty && peers.filter({ parent($0) == folder }).count == 1 {
                    display += "  ·  " + folder
                } else {
                    let index = peers.filter { $0.id < project.id }.count + 1
                    display += "  ·  " + String(index)
                }
            }
            return ProjectGroup(project: project, rows: rows, displayName: display)
        }.sorted { a, b in
            let left = a.rows.first?.phase.priority ?? Int.max
            let right = b.rows.first?.phase.priority ?? Int.max
            if left != right { return left < right }
            if a.project.order != b.project.order { return a.project.order < b.project.order }
            if (a.project == .unassigned) != (b.project == .unassigned) { return b.project == .unassigned }
            if a.project.name != b.project.name { return a.project.name.localizedStandardCompare(b.project.name) == .orderedAscending }
            return a.project.id < b.project.id
        }
    }
}

struct ActiveSessions: Equatable {
    let rows: [Session]
    let codexUnavailable: Bool
    let counts: Summary

    init(_ scanned: [Session]) {
        rows = scanned.filter { $0.phase.active }
        codexUnavailable = scanned.contains { $0.source == .codex && $0.id.isEmpty && $0.phase == .unknown }
        var counts = Summary(rows: rows)
        counts.projects = Set(rows.lazy.filter { $0.project != .unassigned }.map(\.project.id)).count
        self.counts = counts
    }
}
