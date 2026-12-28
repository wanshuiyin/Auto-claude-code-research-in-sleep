import Foundation
import SQLite3

enum Phase: String, Codable {
    case approval, requested, input, stalled, failed, stopped, unknown, working, done, stale

    var priority: Int {
        switch self {
        case .approval: 0
        case .requested, .input: 1
        case .stalled, .failed, .stopped, .unknown: 2
        case .working: 3
        case .done: 4
        case .stale: 5
        }
    }

    var title: String {
        switch self {
        case .approval: "待批准"
        case .requested: "授权请求"
        case .input: "待回复"
        case .stalled: "已停滞"
        case .failed: "失败"
        case .stopped: "已中断"
        case .unknown: "状态未知"
        case .working: "运行中"
        case .done: "已完成"
        case .stale: "已过期"
        }
    }
}

struct Session: Equatable {
    enum Source: String { case claude = "Claude", codex = "Codex" }
    let source: Source
    let id: String
    let title: String
    let phase: Phase
    let updated: Int64
    var detail: String = ""
    var currentTurn: String? = nil
    var directory = ""
    var project: Project = .unassigned
}

private struct StoreError: Error {}
private let day: Int64 = 86400

// Read live stores in place. A checkpointed WAL needs a private snapshot on macOS.
final class SQLiteReader {
    private var temporary: URL?
    var cloned: Bool { temporary != nil }

    // Apple's SQLite can return CANTOPEN for a checkpointed WAL database without
    // sidecars. Only a private APFS clone can be immutable. Never mark the source so.
    func urlForRead(_ file: URL) throws -> String {
        let live = file.absoluteString + "?mode=ro"
        guard Self.noJournal(file) else { return live }
        let input = try FileHandle(forReadingFrom: file)
        defer { try? input.close() }
        guard let header = try input.read(upToCount: 20), header.count == 20,
              header.starts(with: "SQLite format 3\0".utf8), header[18] == 2, header[19] == 2
        else { return live }
        guard let before = Stamp(file), Self.noJournal(file) else { throw StoreError() }
        if temporary == nil {
            let dir = FileManager.default.temporaryDirectory.appendingPathComponent("aris-read-\(UUID())")
            try FileManager.default.createDirectory(at: dir, withIntermediateDirectories: false,
                                                    attributes: [.posixPermissions: 0o700])
            temporary = dir
        }
        guard let copy = temporary?.appendingPathComponent(file.lastPathComponent) else { throw StoreError() }
        var st = stat()
        guard clonefile(file.path, copy.path, UInt32(CLONE_NOFOLLOW)) == 0,
              lstat(copy.path, &st) == 0, st.st_mode & S_IFMT == S_IFREG,
              Stamp(file) == before, Self.noJournal(file) else { throw StoreError() }
        return copy.absoluteString + "?mode=ro&immutable=1"
    }

    private static func noJournal(_ file: URL) -> Bool {
        var st = stat()
        return ["-wal", "-journal"].allSatisfy { lstat(file.path + $0, &st) != 0 && errno == ENOENT }
    }

    func cleanUp() {
        if let temporary {
            try? FileManager.default.removeItem(at: temporary)
            self.temporary = nil
        }
    }
    deinit { cleanUp() }
}

// One read-only connection per pair of stores. Nothing stays in a transaction between scans.
final class CodexStore {
    private var database: OpaquePointer?
    private var query: OpaquePointer?
    private var stateVersion: OpaquePointer?
    private var historyVersion: OpaquePointer?
    private var lastRevision: [Int64] = []
    private var rows: [Turn] = []
    private var loaded: Int64 = 0
    private let reader = SQLiteReader()
    private let sessions: URL
    private var sourceStamps: [Stamp?]?

    private static func stamps(_ paths: [URL]) -> [Stamp?] {
        paths.flatMap { file in [Stamp(file), Stamp(URL(fileURLWithPath: file.path + "-wal"))] }
    }

    func snapshotExpired(_ paths: [URL], now: Int64) -> Bool {
        guard let sourceStamps else { return false }
        return now < loaded || now - loaded >= 60 || Self.stamps(paths) != sourceStamps
    }

    private struct Turn {
        let id, title, status, turnID, rollout: String
        let updated, activity: Int64
        let directory: String
        let project: Project
    }

    init(state: URL, history: URL, sql: String) throws {
        guard !sql.isEmpty else { throw StoreError() }
        sessions = state.deletingLastPathComponent().appendingPathComponent("sessions", isDirectory: true)
        let before = Self.stamps([state, history])
        let mainURL = try reader.urlForRead(state)
        let historyURL = try reader.urlForRead(history)
        if reader.cloned { sourceStamps = before }
        let flags = SQLITE_OPEN_READONLY | SQLITE_OPEN_URI | SQLITE_OPEN_NOMUTEX
        guard sqlite3_open_v2(mainURL, &database, flags, nil) == SQLITE_OK
        else { throw StoreError() }
        sqlite3_busy_timeout(database, 100)
        var attach: OpaquePointer?
        defer { sqlite3_finalize(attach) }
        guard sqlite3_exec(database, "PRAGMA query_only=ON", nil, nil, nil) == SQLITE_OK,
              sqlite3_prepare_v2(database, "ATTACH DATABASE ? AS hist", -1, &attach, nil) == SQLITE_OK,
              sqlite3_bind_text(attach, 1, historyURL, -1,
                                unsafeBitCast(-1, to: sqlite3_destructor_type.self)) == SQLITE_OK,
              sqlite3_step(attach) == SQLITE_DONE,
              sqlite3_db_readonly(database, "main") == 1, sqlite3_db_readonly(database, "hist") == 1,
              sqlite3_exec(database, "PRAGMA cache_size=-1024; PRAGMA hist.cache_size=-1024", nil, nil, nil) == SQLITE_OK,
              prepareQuery(sql),
              sqlite3_prepare_v2(database, "PRAGMA main.data_version", -1, &stateVersion, nil) == SQLITE_OK,
              sqlite3_prepare_v2(database, "PRAGMA hist.data_version", -1, &historyVersion, nil) == SQLITE_OK
        else { throw StoreError() }
    }

    private func prepareQuery(_ sql: String) -> Bool {
        // Keep older schemas useful when optional project metadata is missing.
        func has(_ table: String, _ column: String) -> Bool {
            sqlite3_table_column_metadata(database, "main", table, column, nil, nil, nil, nil, nil) == SQLITE_OK
        }
        var querySQL = sql
        for name in ["rollout_path", "cwd"] where !has("threads", name) {
            querySQL = querySQL.replacingOccurrences(of: "s." + name, with: "NULL")
        }
        if !has("threads", "project_id") || !has("projects", "name") || !has("projects", "id") {
            querySQL = querySQL.replacingOccurrences(
                of: "s.project_id, (SELECT p.name FROM projects p WHERE p.id=s.project_id)", with: "NULL, NULL")
        }
        return sqlite3_prepare_v2(database, querySQL, -1, &query, nil) == SQLITE_OK && query != nil
    }

    // Long-running tools can append to the current rollout before the next SQL
    // item is committed. Inspect metadata only, confined to this thread's directory.
    private func rolloutActivity(_ turn: Turn) -> Int64? {
        guard UUID(uuidString: turn.id) != nil, turn.rollout.hasPrefix(sessions.path + "/"),
              turn.rollout.hasSuffix("-" + turn.id + ".jsonl") else { return nil }
        let file = URL(fileURLWithPath: turn.rollout)
        guard file.resolvingSymlinksInPath().path.hasPrefix(sessions.resolvingSymlinksInPath().path + "/"),
              let stamp = Stamp(file), stamp.regular else { return nil }
        return stamp.seconds * 1000 + stamp.nanos / 1_000_000
    }

    deinit { close() }

    private func close() {
        defer { reader.cleanUp() }
        guard database != nil else { return }
        sqlite3_finalize(stateVersion)
        sqlite3_finalize(historyVersion)
        sqlite3_finalize(query)
        sqlite3_close_v2(database)
        database = nil
    }

    private func version(_ stmt: OpaquePointer?) throws -> Int64 {
        defer { sqlite3_reset(stmt) }
        guard sqlite3_step(stmt) == SQLITE_ROW else { throw StoreError() }
        return sqlite3_column_int64(stmt, 0)
    }

    private func load(now: Int64) throws -> [Turn] {
        func text(_ i: Int32) -> String {
            guard let bytes = sqlite3_column_text(query, i) else { return "" }
            return String(cString: bytes)
        }
        defer { sqlite3_reset(query) }
        guard sqlite3_bind_int64(query, 1, now - day) == SQLITE_OK else { throw StoreError() }
        var turns: [Turn] = []
        while true {
            switch sqlite3_step(query) {
            case SQLITE_DONE: return turns
            case SQLITE_ROW:
                guard ["cli", "vscode", "exec"].contains(text(3)) else { continue }
                let status = text(4)
                let updated = sqlite3_column_int64(query, 2)
                guard updated >= now - day || status == "inProgress" else { continue }
                let seconds = sqlite3_column_int64(query, 5)
                guard (0...Int64.max / 1000).contains(seconds) else { throw StoreError() }
                let activity = max(seconds * 1000, sqlite3_column_int64(query, 6))
                let projectID = text(10)
                let name = text(11)
                let project = projectID.isEmpty || name.isEmpty ? Project.unassigned :
                    Project(id: "server:" + projectID, name: name)
                turns.append(Turn(id: text(0), title: text(1), status: status, turnID: text(7),
                                  rollout: text(8), updated: updated, activity: activity,
                                  directory: text(9), project: project))
            default: throw StoreError()
            }
        }
    }

    func scan(now: Int64, force: Bool = false, notices: PermissionCache = PermissionCache(),
              live: [String: LiveState] = [:]) throws -> [Session] {
        if database != nil {
            let revision = try [version(stateVersion), version(historyVersion)]
            if force || revision != lastRevision || now < loaded || now - loaded >= 60 {
                rows = try load(now: now)
                lastRevision = revision
                loaded = now
            }
            // After a snapshot query keep only metadata. No database copies survive a scan.
            if reader.cloned { close() }
        }
        return rows.compactMap { turn in
            guard turn.updated >= now - day || turn.status == "inProgress" else { return nil }
            let age = (now * 1000 - turn.activity) / 1000
            let phase: Phase
            var updated = turn.activity
            switch turn.status {
            case "inProgress":
                if let state = live[turn.id] {
                    switch state {
                    case .waiting: phase = .approval
                    case .input: phase = .input
                    case .active: phase = .working
                    }
                } else {
                    let request = notices.request(thread: turn.id, turn: turn.turnID, activity: turn.activity, now: now)
                    // Avoid probing old abandoned turns every two seconds.
                    if request != nil || (age >= 300 && turn.updated >= now - day),
                       let progress = rolloutActivity(turn), progress <= (now + 1) * 1000 {
                        updated = max(updated, progress)
                    }
                    if let request, request >= updated {
                        phase = .requested
                        updated = request
                    } else {
                        let quiet = (now * 1000 - updated) / 1000
                        phase = quiet < 300 ? .working : quiet <= 1800 ? .unknown : .stale
                    }
                }
            case "completed": phase = age <= 1800 ? .done : .stale
            case "failed": phase = age <= 1800 ? .failed : .stale
            case "interrupted": phase = age <= 1800 ? .stopped : .stale
            default: phase = .unknown
            }
            return Session(source: .codex, id: turn.id, title: turn.title, phase: phase,
                           updated: updated, currentTurn: turn.status == "inProgress" ? turn.turnID : nil,
                           directory: turn.directory, project: turn.project)
        }
    }
}

struct Stamp: Equatable {
    let inode: UInt64
    let device: Int32
    let seconds, nanos, change, changeNanos, size: Int64
    let regular: Bool

    init?(_ url: URL) {
        var st = stat()
        guard stat(url.path, &st) == 0 else { return nil }
        regular = (st.st_mode & S_IFMT) == S_IFREG
        self.inode = st.st_ino
        self.device = st.st_dev
        self.seconds = Int64(st.st_mtimespec.tv_sec)
        self.nanos = Int64(st.st_mtimespec.tv_nsec)
        self.change = Int64(st.st_ctimespec.tv_sec)
        self.changeNanos = Int64(st.st_ctimespec.tv_nsec)
        self.size = st.st_size
    }
}

// Refresh the cache only on atomic marker replacement or removal. Resolve expiry and
// match both ids on every scan, even when SQLite's data_version has not changed.
struct PermissionCache {
    private var stamp: Stamp?
    private var notices: [String: (turn: String, time: Int64)] = [:]

    mutating func refresh(_ home: URL) {
        let dir = PermissionNotice.directory(home)
        let current = Stamp(dir)
        guard stamp != current else { return }
        stamp = current
        notices.removeAll(keepingCapacity: true)
        guard current != nil, PermissionNotice.privateDirectory(dir.path),
              let names = try? FileManager.default.contentsOfDirectory(atPath: dir.path) else { return }
        for name in names where UUID(uuidString: name) != nil {
            let file = dir.appendingPathComponent(name)
            var st = stat()
            guard lstat(file.path, &st) == 0, st.st_mode & S_IFMT == S_IFREG,
                  st.st_size == 36, st.st_uid == getuid(),
                  let turn = try? String(contentsOf: file, encoding: .utf8),
                  let id = UUID(uuidString: turn) else { continue }
            let ms = Int64(st.st_mtimespec.tv_sec) * 1000 + Int64(st.st_mtimespec.tv_nsec) / 1_000_000
            notices[name.lowercased()] = (id.uuidString.lowercased(), ms)
        }
    }

    func request(thread: String, turn: String, activity: Int64, now: Int64) -> Int64? {
        guard !notices.isEmpty, let event = notices[thread.lowercased()],
              event.turn == turn.lowercased(), event.time >= activity,
              (0..<PermissionNotice.lifetime).contains(now - event.time / 1000) else { return nil }
        return event.time
    }
}

enum LiveState: Equatable { case active, waiting, input }

final class Scanner {
    private let codex, claude: URL
    private let sql: String
    private var store: CodexStore?
    private var notices = PermissionCache()
    private var projects = ProjectIndex()
    private var paths: [URL] = []
    private var ids: [UInt64] = []
    private var registry: [URL: (Stamp, ClaudeInfo)] = [:]
    private var folderStamp: Stamp?
    private var tails: [URL: (Stamp, Phase)] = [:]

    init(home: URL, codex: URL, sql: String) {
        self.codex = codex
        claude = home.appendingPathComponent(".claude")
        self.sql = sql
    }

    private func codexSessions(_ now: Int64, live: [String: LiveState]) -> [Session] {
        do {
            let stamp = Stamp(codex)
            if stamp == nil && !FileManager.default.fileExists(atPath: codex.path) {
                store = nil
                return []
            }
            if store == nil || stamp != folderStamp {
                let files = try FileManager.default.contentsOfDirectory(atPath: codex.path)
                paths = try ["state_", "thread_history_"].map { prefix in
                    let versions = files.compactMap { name -> (UInt64, String)? in
                        guard name.hasPrefix(prefix), name.hasSuffix(".sqlite"),
                              let number = UInt64(name.dropFirst(prefix.count).dropLast(7)) else { return nil }
                        return (number, name)
                    }
                    guard let best = versions.max(by: { $0.0 < $1.0 }) else { throw StoreError() }
                    return codex.appendingPathComponent(best.1)
                }
                folderStamp = stamp
            }
            let current = paths.compactMap { file -> UInt64? in
                guard let stamp = Stamp(file), stamp.regular else { return nil }
                return stamp.inode
            }
            guard current.count == 2 else { throw StoreError() }
            if current != ids || store == nil || store?.snapshotExpired(paths, now: now) == true {
                store = nil
                store = try CodexStore(state: paths[0], history: paths[1], sql: sql)
                ids = current
            }
            notices.refresh(codex)
            return try store?.scan(now: now, notices: notices, live: live) ?? []
        } catch {
            store = nil
            return [Session(source: .codex, id: "", title: "无法读取本机状态", phase: .unknown, updated: 0)]
        }
    }

    func scan(now: Int64, live: [String: LiveState] = [:]) -> [Session] {
        var rows = claudeSessions(now) + codexSessions(now, live: live)
        if rows.contains(where: { $0.phase.active }) {
            projects.refresh(home: codex, now: now)
            for index in rows.indices where rows[index].phase.active {
                rows[index].project = projects.resolve(rows[index])
            }
        }
        return rows.sorted { a, b in
            if a.phase.priority != b.phase.priority { return a.phase.priority < b.phase.priority }
            if a.updated != b.updated { return a.updated > b.updated }
            return a.id < b.id
        }
    }
}

// Keep only the fields the HUD needs. Recompute age and transcript status on every scan.
private struct ClaudeInfo {
    let updated: Int64
    let status, title, pid, detail, cwd: String
    let transcript: URL?

    init?(_ file: URL, claude: URL) {
        guard let data = try? Data(contentsOf: file),
              let info = try? JSONSerialization.jsonObject(with: data) as? [String: Any],
              !info.isEmpty else { return nil }
        updated = max(0, Int64("\(info["updatedAt"] ?? 0)") ?? 0)
        status = info["status"] as? String ?? ""
        pid = String(Int32("\(info["pid"] ?? "")") ?? Int32(file.deletingPathExtension().lastPathComponent) ?? 0)
        cwd = info["cwd"] as? String ?? ""
        let name = info["name"] as? String ?? ""
        let fallback = (cwd as NSString).lastPathComponent
        title = name.isEmpty ? (fallback.isEmpty ? "Claude" : fallback) : name
        detail = status == "waiting" ? info["waitingFor"] as? String ?? "" : ""
        if let id = info["sessionId"] as? String, !id.isEmpty, !cwd.isEmpty,
           !id.contains("/"), !id.contains("\0"), !cwd.contains("\0") {
            let slug = cwd.replacingOccurrences(of: "[/_.]", with: "-", options: .regularExpression)
            transcript = claude.appendingPathComponent("projects/\(slug)/\(id).jsonl")
        } else {
            transcript = nil
        }
    }
}

private extension Scanner {
    func claudeSessions(_ now: Int64) -> [Session] {
        let folder = claude.appendingPathComponent("sessions")
        guard let names = try? FileManager.default.contentsOfDirectory(atPath: folder.path) else {
            registry.removeAll()
            tails.removeAll()
            return []
        }
        var active = Set<URL>()
        var next: [URL: (Stamp, ClaudeInfo)] = [:]
        defer {
            registry = next
            tails = tails.filter { active.contains($0.key) }
        }
        return names.compactMap { name in
            guard name.hasSuffix(".json"), !name.hasPrefix("session-") else { return nil }
            let file = folder.appendingPathComponent(name)
            guard let stamp = Stamp(file), stamp.regular, stamp.size <= 1024 * 1024 else { return nil }
            let cached = registry[file]
            guard let info = cached?.0 == stamp ? cached?.1 : ClaudeInfo(file, claude: claude) else { return nil }
            next[file] = (stamp, info)
            let age = (now * 1000 - info.updated) / 1000
            let phase: Phase
            switch info.status {
            case "waiting": phase = .approval
            case _ where age > 1800: phase = .stale
            case "busy" where age < 300, "shell": phase = .working
            default:
                if let path = info.transcript {
                    active.insert(path)
                    phase = transcript(path, age: age)
                } else { phase = .done }
            }
            return Session(source: .claude, id: info.pid, title: info.title, phase: phase,
                           updated: info.updated, detail: info.detail, directory: info.cwd)
        }
    }

    func transcript(_ url: URL, age: Int64) -> Phase {
        guard let stamp = Stamp(url), stamp.regular, stamp.size > 0 else { return .done }
        if let (key, phase) = tails[url], key == stamp {
            return phase == .unknown ? (age < 300 ? .working : .done) : phase
        }
        guard let handle = try? FileHandle(forReadingFrom: url) else { return .done }
        defer { try? handle.close() }
        let length = 256 * 1024
        let offset = max(0, stamp.size - Int64(length))
        guard (try? handle.seek(toOffset: UInt64(offset))) != nil,
              let data = try? handle.read(upToCount: length) else { return .done }
        // Walk the tail backwards. We need the newest assistant and whether
        // anything was queued after the last end_turn. Older text cannot change
        // the answer once we have both facts.
        var result: Phase?
        var queued = false
        var end = data.endIndex
        var remaining = 40
        let newline = Data([10])
        scan: while end > data.startIndex && remaining > 0 {
            let start = data.range(of: newline, options: .backwards, in: data.startIndex..<end)?.upperBound
                ?? data.startIndex
            if start == data.startIndex && offset > 0 { break }
            let line = data[start..<end]
            end = max(data.startIndex, start - 1)
            guard !line.isEmpty else { continue }
            remaining -= 1
            guard let obj = try? JSONSerialization.jsonObject(with: line) as? [String: Any] else { continue }
            switch obj["type"] as? String {
            case "queue-operation": queued = true
            case "assistant":
                let message = obj["message"] as? [String: Any]
                let reason = message?["stop_reason"] as? String
                if result == nil {
                    switch reason {
                    case "end_turn", "stop_sequence": result = .done
                    case "tool_use": result = .stalled
                    default: result = .unknown
                    }
                }
                if reason == "end_turn" { break scan }
            default: break
            }
            if queued && result != nil { break }
        }
        let phase = queued && result != nil ? Phase.working : result ?? .done
        tails[url] = (stamp, phase)
        return phase == .unknown ? (age < 300 ? .working : .done) : phase
    }
}

extension Summary {
    init(rows: [Session]) {
        self.init()
        for row in rows where row.phase != .stale {
            if row.source == .codex { codex += 1 } else { claude += 1 }
            switch row.phase {
            case .approval:
                approvals += 1
                attention += 1
            case .requested:
                requests += 1
                attention += 1
            case .working: working += 1
            case .done: done += 1
            default: attention += 1
            }
        }
    }
}
