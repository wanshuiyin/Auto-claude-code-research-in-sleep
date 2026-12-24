import Foundation

// This no-UI consumer stays connected across a complete fixture turn, unlike
// --approval-check which tests attaching in the middle of a pending request.
@main @MainActor struct LiveStatusTests {
    static func main() {
        guard let path = ProcessInfo.processInfo.environment["CODEX_HOME"] else { exit(2) }
        let live = LiveStatus(home: URL(fileURLWithPath: path))
        let end = Date().addingTimeInterval(25)
        func emit(_ text: String) { FileHandle.standardOutput.write(Data("\(text)\n".utf8)) }
        live.changed = {
            let states = live.states.values
            if states.contains(.waiting) { emit("waiting") }
            else if states.contains(.input) { emit("input") }
            else if states.contains(.active) { emit("active") }
            else { emit("idle") }
        }
        live.tick([])
        while Date() < end && !live.ready { RunLoop.main.run(until: Date().addingTimeInterval(0.01)) }
        guard live.initialized else { exit(3) }
        emit("connected")
        while Date() < end && live.initialized { RunLoop.main.run(until: Date().addingTimeInterval(0.05)) }
        guard !live.initialized && live.states.isEmpty else { exit(4) }
        emit("disconnected")
    }
}
