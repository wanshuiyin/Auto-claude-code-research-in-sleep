import Foundation

// Only these fields are decoded. Commands, arguments, paths and transcripts are never saved.
struct PermissionNotice: Decodable {
    let session_id: UUID
    let turn_id: UUID
    let hook_event_name: String
    let agent_id: String?

    static let lifetime: Int64 = 15 * 60
    static let folder = "aris-monitor-signals"

    static func directory(_ home: URL) -> URL {
        home.appendingPathComponent(folder, isDirectory: true)
    }

    static func privateDirectory(_ path: String) -> Bool {
        var st = stat()
        return lstat(path, &st) == 0 && st.st_mode & S_IFMT == S_IFDIR &&
            st.st_uid == getuid() && st.st_mode & 0o077 == 0
    }

    static func record(_ data: Data, in home: URL) {
        guard let event = try? JSONDecoder().decode(Self.self, from: data),
              event.hook_event_name == "PermissionRequest", event.agent_id == nil else { return }
        let dir = directory(home)
        guard mkdir(dir.path, 0o700) == 0 || errno == EEXIST, privateDirectory(dir.path) else { return }
        let file = dir.appendingPathComponent(event.session_id.uuidString.lowercased())
        do {
            try Data(event.turn_id.uuidString.lowercased().utf8).write(to: file, options: .atomic)
        } catch { return }

        // Prune only our expired marker files, and only when another request arrives.
        let cutoff = time(nil) - Int(lifetime)
        for name in (try? FileManager.default.contentsOfDirectory(atPath: dir.path)) ?? [] {
            guard UUID(uuidString: name) != nil else { continue }
            let path = dir.appendingPathComponent(name).path
            var st = stat()
            if lstat(path, &st) == 0, st.st_mode & S_IFMT == S_IFREG,
               st.st_uid == getuid(), st.st_mtimespec.tv_sec < cutoff { unlink(path) }
        }
    }
}
