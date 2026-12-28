import Foundation

// A one-way asynchronous observer. Never print a decision, change permissions or launch an app.
@main struct PermissionHook {
    static func main() {
        let home: URL
        if let path = ProcessInfo.processInfo.environment["CODEX_HOME"], !path.isEmpty {
            guard path.hasPrefix("/") else { return }
            home = URL(fileURLWithPath: path, isDirectory: true)
        } else {
            home = FileManager.default.homeDirectoryForCurrentUser.appendingPathComponent(".codex")
        }
        var data = Data()
        while let chunk = try? FileHandle.standardInput.read(upToCount: 65536), !chunk.isEmpty {
            guard data.count + chunk.count <= 1024 * 1024 else { return }
            data.append(chunk)
        }
        umask(0o077)
        PermissionNotice.record(data, in: home)
    }
}
