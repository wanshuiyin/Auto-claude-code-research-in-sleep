import Foundation

// One process and one scanner for all iterations of a case. The Python driver
// controls fixture timestamps outside the timed region and checks every result.
@main struct Scan {
    static func main() throws {
        let home = URL(fileURLWithPath: CommandLine.arguments[1], isDirectory: true)
        let sql = try String(contentsOfFile: "Codex.sql", encoding: .utf8)
        let scanner = Scanner(home: home, codex: home.appendingPathComponent(".codex"), sql: sql)
        while readLine() != nil {
            autoreleasepool {
                let start = DispatchTime.now().uptimeNanoseconds
                let rows = scanner.scan(now: Int64(Date().timeIntervalSince1970))
                let elapsed = DispatchTime.now().uptimeNanoseconds - start
                let counts = Summary(rows: rows)
                let line = "\(elapsed) \(rows.count) \(counts.working) \(counts.approvals)\n"
                FileHandle.standardOutput.write(Data(line.utf8))
            }
        }
    }
}
