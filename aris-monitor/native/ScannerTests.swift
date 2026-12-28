import Foundation
import SQLite3

// These tests only write into a fresh temporary directory. The monitor sees it read-only.
private final class Writer {
    var db: OpaquePointer?
    init(_ file: URL) {
        precondition(sqlite3_open(file.path, &db) == SQLITE_OK)
        run("PRAGMA journal_mode=WAL")
    }
    func run(_ sql: String) {
        let rc = sqlite3_exec(db, sql, nil, nil, nil)
        precondition(rc == SQLITE_OK, String(cString: sqlite3_errmsg(db)))
    }
    deinit { sqlite3_close(db) }
}

@main struct ScannerTests {
    static let now: Int64 = 1_812_000_000
    static var files: FileManager { .default }

    static func main() throws {
        let home = files.temporaryDirectory.appendingPathComponent("aris tests #\(UUID())")
        try files.createDirectory(at: home, withIntermediateDirectories: true)
        defer { try? files.removeItem(at: home) }
        let codex = home.appendingPathComponent(".codex")
        let sql = try String(contentsOfFile: "Codex.sql", encoding: .utf8)
        let scanner = Scanner(home: home, codex: codex, sql: sql)
        precondition(scanner.scan(now: now).isEmpty)
        try files.createDirectory(at: codex, withIntermediateDirectories: false)
        precondition(scanner.scan(now: now).first?.phase == .unknown)
        precondition(tryList(codex).isEmpty)
        try checkClaude(home, scanner)
        try checkCodex(codex, scanner)
        try checkProjects(home, sql)
        try checkPermissions(home, sql)
        try checkCheckpointedStores(home, sql)
        try checkWidget(home)
        print("PASS  read-only scanner · WAL · aging · approvals · damaged stores · widget refresh")
    }

    static func tryList(_ directory: URL) -> [String] {
        (try? files.contentsOfDirectory(atPath: directory.path)) ?? ["unreadable"]
    }

    static func checkClaude(_ home: URL, _ scanner: Scanner) throws {
        let sessions = home.appendingPathComponent(".claude/sessions")
        let project = home.appendingPathComponent(".claude/projects/-demo")
        for folder in [sessions, project] { try files.createDirectory(at: folder, withIntermediateDirectories: true) }
        let log = project.appendingPathComponent("agent.jsonl")
        func write(_ value: String, to file: URL) throws {
            try value.write(to: file, atomically: true, encoding: .utf8)
        }
        func rows(_ time: Int64 = now) -> [Session] { scanner.scan(now: time).filter { $0.source == .claude } }
        try write(#"{"status":"waiting","waitingFor":"tool","updatedAt":1}"#, to: sessions.appendingPathComponent("100.json"))
        try write(#"{"status":"waiting"}"#, to: sessions.appendingPathComponent("session-older.json"))
        try write("{", to: sessions.appendingPathComponent("900.json"))
        let active = sessions.appendingPathComponent("200.json")
        try write(#"{"cwd":"/demo","sessionId":"agent","updatedAt":\#(now * 1000),"status":"idle"}"#, to: active)
        let assistant = #"{"type":"assistant","message":{"stop_reason":"end_turn"}}"#
        let queue = #"{"type":"queue-operation"}"#
        try write(String(repeating: "x", count: 300000) + "\n" + assistant + "\n" + queue + "\n{", to: log)
        let result = rows()
        precondition(result.map(\.phase) == [.approval, .working])
        precondition(result[0].id == "100" && result[0].detail == "tool" && result[1].title == "demo")
        try write(queue + "\n" + assistant, to: log)
        precondition(rows()[1].phase == .done)
        let tool = assistant.replacingOccurrences(of: "end_turn", with: "tool_use")
        try write(tool, to: log)
        precondition(rows()[1].phase == .stalled)
        try write([queue, assistant, tool, "{"].joined(separator: "\n"), to: log)
        precondition(rows()[1].phase == .stalled)
        try write([assistant, queue, tool, ""].joined(separator: "\n"), to: log)
        precondition(rows()[1].phase == .working)
        try write(queue + "\n", to: log)
        precondition(rows()[1].phase == .done)
        let padding = String(repeating: "{}\n", count: 39)
        try write(tool + "\n" + padding, to: log)
        precondition(rows()[1].phase == .stalled)
        try write(tool + "\n" + padding + "{}\n", to: log)
        precondition(rows()[1].phase == .done)
        try write(#"{"type":"assistant","message":{}}"#, to: log)
        precondition(rows(now + 299)[1].phase == .working && rows(now + 300)[1].phase == .done)
        try write(#"{"status":"shell","updatedAt":\#(now * 1000)}"#, to: active)
        precondition(rows(now + 301)[1].phase == .working)
        precondition(rows(now + 1801).map(\.phase) == [.approval, .stale])
        try files.removeItem(at: active)
        precondition(rows().count == 1)
    }

    static func checkCodex(_ folder: URL, _ scanner: Scanner) throws {
        let state = Writer(folder.appendingPathComponent("state_5.sqlite"))
        let history = Writer(folder.appendingPathComponent("thread_history_1.sqlite"))
        state.run("""
            CREATE TABLE threads(id TEXT PRIMARY KEY, name, title, updated_at, source, archived);
            INSERT INTO threads VALUES
              ('live','','name fallback',\(now - 86401),'cli',0),
              ('done',NULL,'done',\(now),'vscode',0),
              ('fail','','',\(now),'exec',0),
              ('stop','','',\(now),'exec',0),
              ('unknown','','',\(now),'exec',0),
              ('sub','','',\(now),'subagent',0),
              ('hidden','','',\(now),'cli',1);
            """)
        history.run("""
            CREATE TABLE thread_turns(thread_id,turn_id,status,started_at,completed_at,rollout_ordinal);
            CREATE TABLE thread_items(thread_id,turn_id,created_at_ms,started_at_ms,completed_at_ms);
            INSERT INTO thread_turns VALUES
              ('live','a','inProgress',\(now-400),NULL,0),
              ('done','b','completed',\(now-100),\(now-1),2),
              ('done','a','inProgress',\(now),NULL,1),
              ('fail','a','failed',\(now),NULL,0),
              ('stop','a','interrupted',\(now),NULL,0);
            INSERT INTO thread_items VALUES ('live','a',\(now * 1000),NULL,NULL);
            """)
        func rows(_ at: Int64 = now) -> [String: Session] {
            let all = scanner.scan(now: at)
            precondition(all.first?.phase == .approval)
            let codex = all.filter { $0.source == .codex }
            precondition(!codex.contains { $0.phase == .approval })
            return Dictionary(uniqueKeysWithValues: codex.map { ($0.id, $0) })
        }
        let before = rows()
        precondition(before.count == 5 && before["live"]?.phase == .working && before["live"]?.title == "name fallback")
        precondition(before["done"]?.phase == .done && before["fail"]?.phase == .failed &&
                     before["stop"]?.phase == .stopped && before["unknown"]?.phase == .unknown)
        precondition(rows(now + 299)["live"]?.phase == .working)
        precondition(rows(now + 300)["live"]?.phase == .unknown)
        precondition(rows(now + 1801)["live"]?.phase == .stale)

        // Both stores use live WAL connections. A revision in either one invalidates cached metadata.
        history.run("UPDATE thread_items SET created_at_ms = \((now + 1802) * 1000)")
        precondition(rows(now + 1802)["live"]?.phase == .working)
        state.run("UPDATE threads SET archived=1 WHERE id='done'")
        precondition(rows(now + 1803)["done"] == nil)
        history.run("UPDATE thread_turns SET status='completed' WHERE thread_id='live'")
        precondition(rows(now + 1804)["live"] == nil)
        var log: Int32 = 0, checkpoint: Int32 = 0
        precondition(sqlite3_wal_checkpoint_v2(history.db, "main", SQLITE_CHECKPOINT_TRUNCATE,
                                              &log, &checkpoint) == SQLITE_OK)
        precondition(log == 0 && checkpoint == 0)
        let bad = folder.appendingPathComponent("state_10.sqlite")
        try Data("corrupt".utf8).write(to: bad)
        precondition(rows()[""]?.phase == .unknown)
        let descriptors = tryList(URL(fileURLWithPath: "/dev/fd")).count
        for _ in 0..<200 { precondition(rows()[""]?.phase == .unknown) }
        precondition(tryList(URL(fileURLWithPath: "/dev/fd")).count <= descriptors + 2)
        try files.removeItem(at: bad)
        precondition(rows()["fail"]?.phase == .failed)
        let replacement = Writer(bad)
        replacement.run("CREATE TABLE threads(id,name,title,updated_at,source,archived)")
        precondition(rows().isEmpty)
        replacement.run("INSERT INTO threads VALUES ('new','','ok',\(now),'cli',0)")
        precondition(rows()["new"]?.title == "ok")
    }

    static func checkProjects(_ home: URL, _ sql: String) throws {
        let root = home.appendingPathComponent("project fixtures")
        let folder = root.appendingPathComponent(".codex")
        let registry = root.appendingPathComponent(".claude/sessions")
        for url in [folder, registry] { try files.createDirectory(at: url, withIntermediateDirectories: true) }
        let state = Writer(folder.appendingPathComponent("state_5.sqlite"))
        let history = Writer(folder.appendingPathComponent("thread_history_1.sqlite"))
        let monitor = Scanner(home: root, codex: folder, sql: sql)
        let settings = folder.appendingPathComponent(".codex-global-state.sqlite")
        let legacy = folder.appendingPathComponent(".codex-global-state.json")
        let roots = #"{"a":{"name":"Personal","rootPaths":["/lab","/other","/shared"]},"b":{"name":"Team","rootPaths":["/lab/sub","/shared"]}}"#
        let assignments = #"{"pinned":{"projectKind":"local","projectId":"a"}}"#
        state.run("""
            CREATE TABLE threads(id TEXT PRIMARY KEY, name, title, updated_at, source, archived, cwd, project_id);
            CREATE TABLE projects(id TEXT PRIMARY KEY, name);
            INSERT INTO projects VALUES ('s','Server');
            INSERT INTO threads VALUES
                ('pinned','private title','',\(now),'vscode',0,'/lab/sub','s'),
                ('nested','','',\(now),'cli',0,'/lab/sub/path',NULL),
                ('other','','',\(now),'cli',0,'/other/path/',NULL),
                ('bound','','',\(now),'cli',0,'/lab2',NULL),
                ('loose','','',\(now),'vscode',0,'/lab','s'),
                ('server','','',\(now),'cli',0,'/lab','s'),
                ('ambiguous','','',\(now),'exec',0,'/shared',NULL),
                ('one','','',\(now),'cli',0,'/one/cache',NULL),
                ('two','','',\(now),'cli',0,'/two/cache',NULL),
                ('archived','','',\(now),'cli',1,'/lab',NULL),
                ('subagent','','',\(now),'subagent',0,'/lab',NULL);
            """)
        history.run("""
            CREATE TABLE thread_turns(thread_id,turn_id,status,started_at,completed_at,rollout_ordinal);
            CREATE TABLE thread_items(thread_id,turn_id,created_at_ms,started_at_ms,completed_at_ms);
            """)
        for id in ["pinned","nested","other","bound","loose","server","ambiguous","one","two","archived","subagent"] {
            history.run("INSERT INTO thread_turns VALUES ('\(id)','x','inProgress',\(now),NULL,0)")
        }
        let claude = registry.appendingPathComponent("99.json")
        try Data(#"{"cwd":"/lab/sub/test","status":"busy","updatedAt":\#(now * 1000)}"#.utf8).write(to: claude)
        func scan(_ live: [String: LiveState] = [:]) -> ActiveSessions {
            ActiveSessions(monitor.scan(now: now, live: live))
        }
        func projects() -> [String: Project] {
            Dictionary(uniqueKeysWithValues: scan().rows.map { ($0.id, $0.project) })
        }
        precondition(projects()["pinned"]?.name == "Server")
        try Data(#"{"local-projects":\#(roots),"thread-project-assignments":\#(assignments)}"#.utf8).write(to: legacy)
        precondition(projects()["pinned"]?.name == "Personal")
        let db = Writer(settings)
        db.run("""
            CREATE TABLE settings(scope, key, value, PRIMARY KEY(scope,key));
            INSERT INTO settings VALUES
              ('global','local-projects','\(roots)'),
              ('global','thread-project-assignments','\(assignments)'),
              ('global','projectless-thread-ids','["loose"]'),
              ('global','project-order','["b","a"]'),
              ('atom','local-projects','{}');
            """)
        let original = projects()
        precondition(original.count == 10 && original["pinned"]?.name == "Personal")
        precondition(original["other"] == original["pinned"] && original["nested"] == original["99"])
        precondition(original["nested"]?.name == "Team" && original["bound"]?.name == "lab2")
        precondition(original["ambiguous"]?.name == "shared" && original["loose"] == .unassigned)
        precondition(original["server"]?.name == "Server" && original["one"] != original["two"])
        let initial = scan()
        let groups = ProjectGroup.make(initial.rows)
        precondition(groups.prefix(2).map(\.project.name) == ["Team", "Personal"])
        precondition(Set(groups.filter { $0.project.name == "cache" }.map(\.displayName)) == ["cache  ·  one","cache  ·  two"])
        precondition(groups.last?.project == .unassigned && initial.counts.projects == 7 && initial.counts.active == 10)
        precondition(ProjectGroup.make(scan(["server": .waiting]).rows).first?.project.name == "Server")
        let payload = String(decoding: try JSONEncoder().encode(Snapshot(counts: initial.counts, date: .now, online: true)), as: UTF8.self)
        for word in ["Personal", "Team", "private title", "/lab", "pinned"] { precondition(!payload.contains(word)) }

        db.run("""
            INSERT INTO settings VALUES
              ('global','pinned-project-ids','["a"]'),
              ('global','app-server-project-id-by-legacy-project-id-by-host','{"host":{"a":"s"}}');
            """)
        precondition(projects()["server"] == projects()["other"])
        precondition(ProjectGroup.make(scan().rows).first?.project.name == "Personal")
        db.run("DELETE FROM settings WHERE key IN ('pinned-project-ids','app-server-project-id-by-legacy-project-id-by-host')")

        // Move a thread and rename a project without a new turn or activity timestamp.
        db.run("""
            UPDATE settings SET value=replace(value,'Team','Renamed') WHERE key='local-projects';
            UPDATE settings SET value='{"pinned":{"projectKind":"local","projectId":"b"}}' WHERE key='thread-project-assignments';
            """)
        precondition(projects()["pinned"]?.name == "Renamed" && projects()["pinned"] == projects()["99"])
        db.run("UPDATE settings SET value='{' WHERE key='thread-project-assignments'")
        precondition(projects()["pinned"]?.name == "Server" && projects()["99"]?.name == "Renamed")
        db.run("PRAGMA wal_checkpoint(TRUNCATE)")
        let offline = root.appendingPathComponent("closed")
        try files.createDirectory(at: offline, withIntermediateDirectories: false)
        try Data(contentsOf: settings).write(to: offline.appendingPathComponent(settings.lastPathComponent))
        var index = ProjectIndex()
        index.refresh(home: offline, now: now)
        let row = Session(source: .claude, id: "99", title: "", phase: .working, updated: 0, directory: "/lab/sub/test")
        precondition(index.resolve(row).name == "Renamed" && tryList(offline) == [settings.lastPathComponent])
        history.run("UPDATE thread_turns SET status='completed'")
        try files.removeItem(at: claude)
        precondition(scan().rows.isEmpty && scan().counts.projects == 0 && !scan().codexUnavailable)
        print("PASS  project membership · nested and shared roots · sidebar order · live changes · active counts · private widget")
    }

    static func checkPermissions(_ home: URL, _ sql: String) throws {
        let folder = home.appendingPathComponent("approvals")
        let sessions = folder.appendingPathComponent("sessions/2026/12/21")
        try files.createDirectory(at: sessions, withIntermediateDirectories: true)
        let state = Writer(folder.appendingPathComponent("state_5.sqlite"))
        let history = Writer(folder.appendingPathComponent("thread_history_1.sqlite"))
        let scanner = Scanner(home: home, codex: folder, sql: sql)
        let id = UUID().uuidString.lowercased()
        let other = UUID().uuidString.lowercased()
        let turn = UUID().uuidString.lowercased()
        let rollout = sessions.appendingPathComponent("rollout-fixture-\(id).jsonl")
        let now = Int64(Date().timeIntervalSince1970)
        state.run("""
            CREATE TABLE threads(id TEXT PRIMARY KEY, name, title, updated_at, source, archived, rollout_path);
            INSERT INTO threads VALUES
              ('\(id)','','primary',\(now),'cli',0,'\(rollout.path)'),
              ('\(other)','','other',\(now),'vscode',0,'');
            """)
        history.run("""
            CREATE TABLE thread_turns(thread_id,turn_id,status,started_at,completed_at,rollout_ordinal);
            CREATE TABLE thread_items(thread_id,turn_id,created_at_ms,started_at_ms,completed_at_ms);
            INSERT INTO thread_turns VALUES
              ('\(id)','\(turn)','inProgress',\(now-600),NULL,0),
              ('\(other)','\(turn)','inProgress',\(now-5),NULL,0);
            """)
        let dir = PermissionNotice.directory(folder)
        let file = dir.appendingPathComponent(id)
        func record(_ thread: String, _ turnID: String, _ event: String = "PermissionRequest", agent: String? = nil) {
            var info = ["session_id": thread, "turn_id": turnID, "hook_event_name": event, "tool_input": "private"]
            info["agent_id"] = agent
            PermissionNotice.record(try! JSONEncoder().encode(info), in: folder)
        }
        func check(_ expected: Phase, time: Int64 = now + 1, live: [String: LiveState] = [:]) {
            let local = scanner.scan(now: time, live: live).filter { $0.source == .codex }
            precondition(local.first { $0.id == id }?.phase == expected, "expected \(expected) at \(time)")
            let summary = Summary(rows: local)
            precondition(summary.approvals == (expected == .approval ? 1 : 0))
            precondition(summary.requests == (expected == .requested ? 1 : 0))
        }
        check(.unknown)
        record(id, turn, "PostToolUse")
        record(id, turn, agent: "child")
        record("../bad", turn)
        record(id, "bad")
        PermissionNotice.record(Data("{".utf8), in: folder)
        precondition(!files.fileExists(atPath: dir.path))
        try files.createSymbolicLink(at: dir, withDestinationURL: sessions)
        record(id, turn)
        precondition(tryList(sessions).isEmpty)
        try files.removeItem(at: dir)
        record(id, other)
        check(.unknown)
        record(id, turn)
        let payload = try String(contentsOf: file, encoding: .utf8)
        precondition(payload == turn && tryList(dir) == [id])
        check(.requested)
        check(.unknown, time: now - 1)
        check(.unknown, time: now + PermissionNotice.lifetime + 1)
        check(.approval, live: [id: .waiting, other: .active])
        check(.input, live: [id: .input])
        check(.working, live: [id: .active])
        check(.requested)
        // No database revision occurs between the last check and this one.
        try Data().write(to: rollout)
        try files.setAttributes([.modificationDate: Date(timeIntervalSince1970: Double(now+3))], ofItemAtPath: rollout.path)
        check(.working, time: now + 4)
        check(.working, time: now + 302)
        check(.unknown, time: now + 303)
        check(.stale, time: now + 1804)
        try files.removeItem(at: rollout)
        history.run("INSERT INTO thread_items VALUES ('\(id)','\(turn)',0,NULL,\((now+5)*1000))")
        check(.working, time: now + 6)
        history.run("UPDATE thread_turns SET status='interrupted' WHERE thread_id='\(id)'")
        check(.stopped, live: [id: .waiting])
        history.run("UPDATE thread_turns SET status='completed' WHERE thread_id='\(id)'")
        check(.done, live: [id: .waiting])
        history.run("INSERT INTO thread_turns VALUES ('\(id)','\(other)','inProgress',\(now),NULL,1)")
        check(.working)
        record(id, other)
        record(other, turn)
        let two = scanner.scan(now: now + 2).filter { $0.source == .codex }
        precondition(Summary(rows: two).requests == 2)
        state.run("UPDATE threads SET archived=1 WHERE id='\(id)'")
        precondition(!scanner.scan(now: now+2, live: [id: .waiting]).contains { $0.id == id })
        try files.setAttributes([.modificationDate: Date(timeIntervalSince1970: Double(now-1800))], ofItemAtPath: file.path)
        record(other, turn)
        precondition(!files.fileExists(atPath: file.path))
        print("PASS  permission requests · approval vs input · isolation · expiry · interrupt · rollover · parallel turns")
    }

    static func checkCheckpointedStores(_ home: URL, _ sql: String) throws {
        let folder = home.appendingPathComponent("checkpointed")
        try files.createDirectory(at: folder, withIntermediateDirectories: false)
        let stateFile = folder.appendingPathComponent("state_5.sqlite")
        let historyFile = folder.appendingPathComponent("thread_history_1.sqlite")
        // Model a clean WAL shutdown. Only checkpointed fixture data is copied.
        for (file, schema) in [
            (stateFile, "CREATE TABLE threads(id,name,title,updated_at,source,archived); " +
                "INSERT INTO threads VALUES('a','','demo',\(now),'cli',0)"),
            (historyFile, "CREATE TABLE thread_turns(thread_id,turn_id,status,started_at,completed_at,rollout_ordinal); " +
                "CREATE TABLE thread_items(thread_id,turn_id,created_at_ms,started_at_ms,completed_at_ms); " +
                "INSERT INTO thread_turns VALUES('a','x','inProgress',\(now),NULL,0)")
        ] {
            let source = home.appendingPathComponent(file.lastPathComponent)
            let db = Writer(source)
            db.run(schema)
            db.run("PRAGMA wal_checkpoint(TRUNCATE)")
            try Data(contentsOf: source).write(to: file)
        }
        let monitor = Scanner(home: home, codex: folder, sql: sql)
        func status() -> Phase? { monitor.scan(now: now).first { $0.source == .codex }?.phase }
        precondition(status() == .working && status() == .working)
        precondition(tryList(folder).count == 2)
        let history = Writer(historyFile)
        history.run("UPDATE thread_turns SET status='completed'")
        precondition(status() == .done)
        let state = Writer(stateFile)
        state.run("UPDATE threads SET archived=1")
        precondition(status() == nil)
    }

    static func checkWidget(_ home: URL) throws {
        let url = home.appendingPathComponent("summary/widget.json")
        let date = Date(timeIntervalSince1970: TimeInterval(now))
        var publisher = SnapshotPublisher()
        var counts = Summary(working: 2, codex: 2)
        func publish(_ time: TimeInterval, online: Bool = true) -> Bool {
            try! publisher.publish(counts, online: online, now: date.addingTimeInterval(time), to: url)
        }
        precondition(Snapshot.read(from: url) == nil)
        precondition(publish(0))
        counts.working = 1
        counts.done = 1
        precondition(!publish(10) && !publish(59) && publish(60) && !publish(120))
        let snapshot = Snapshot.read(from: url)
        precondition(snapshot?.counts == counts && snapshot?.date == date.addingTimeInterval(10))
        let json = try JSONSerialization.jsonObject(with: Data(contentsOf: url)) as! [String: Any]
        precondition(Set(json.keys) == ["date","counts","online"])
        precondition(publish(610))
        precondition(publish(611, online: false) && Snapshot.read(from: url)?.online == false)
        try Data("{".utf8).write(to: url)
        precondition(Snapshot.read(from: url) == nil)
    }
}
