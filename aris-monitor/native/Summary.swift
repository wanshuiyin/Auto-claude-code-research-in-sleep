import Foundation

struct Summary: Codable, Equatable {
    var working = 0
    var attention = 0
    var approvals = 0
    var requests = 0
    var done = 0
    var codex = 0
    var claude = 0
    var projects = 0
    var active: Int { working + attention }
}

struct Snapshot: Codable {
    static let kind = "ARISMonitorSummary"
    static let url: URL = {
        let home = getpwuid(getuid()).map { URL(fileURLWithPath: String(cString: $0.pointee.pw_dir), isDirectory: true) }
            ?? FileManager.default.homeDirectoryForCurrentUser
        return home.appendingPathComponent("Library/Application Support/ARIS Monitor/widget.json")
    }()

    let counts: Summary
    let date: Date
    var online: Bool

    static func read(from url: URL = Self.url) -> Snapshot? {
        guard let data = try? Data(contentsOf: url) else { return nil }
        return try? JSONDecoder().decode(Snapshot.self, from: data)
    }

    func save(to url: URL = Self.url) throws {
        try FileManager.default.createDirectory(at: url.deletingLastPathComponent(),
                                                withIntermediateDirectories: true,
                                                attributes: [.posixPermissions: 0o700])
        try JSONEncoder().encode(self).write(to: url, options: .atomic)
    }
}

// Coalesce quick state changes, and deliver the latest one after the throttle expires.
struct SnapshotPublisher {
    private var last: Snapshot?
    private var nextReload = Date.distantPast
    private var retryAfter = Date.distantPast
    private var pending = false

    mutating func publish(_ counts: Summary, online: Bool, now: Date, to url: URL = Snapshot.url) throws -> Bool {
        guard !online || now >= retryAfter else { return false }
        let age = now.timeIntervalSince(last?.date ?? .distantPast)
        if counts != last?.counts || online != last?.online || age >= 600 || age < 0 {
            let snapshot = Snapshot(counts: counts, date: now, online: online)
            do {
                try snapshot.save(to: url)
                last = snapshot
                pending = true
            } catch {
                retryAfter = now.addingTimeInterval(60)
                throw error
            }
        }
        guard pending && (!online || now >= nextReload || age < 0) else { return false }
        pending = false
        nextReload = now.addingTimeInterval(60)
        return true
    }
}
