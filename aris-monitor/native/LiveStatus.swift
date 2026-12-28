import Foundation
import Network

// Read-only observer for a shared Codex App Server. Never start a server, take
// ownership of a thread, subscribe to conversation items, or answer a request.
@MainActor final class LiveStatus {
    private let home: URL
    private let socket: URL
    private var connection: NWConnection?
    private var nextAttempt = Date.distantPast
    private var deadline = Date.distantFuture
    private var nextSync = Date.distantPast
    private var candidates = Set<String>()
    private var reads: [Int: String] = [:]
    private var serial = 2
    private var syncing = false
    private(set) var initialized = false
    private(set) var states: [String: LiveState] = [:]
    var changed: (() -> Void)?
    var ready: Bool { connection == nil || (initialized && !syncing && reads.isEmpty) }

    init(home: URL) {
        self.home = home
        socket = home.appendingPathComponent("app-server-control/app-server-control.sock")
    }

    func tick(_ rows: [Session], now: Date = .now) {
        candidates = Set(rows.compactMap { $0.currentTurn == nil ? nil : $0.id })
        if connection != nil {
            if now >= deadline { stop(); return }
            if initialized && !syncing && reads.isEmpty && now >= nextSync { sync() }
            return
        }
        guard now >= nextAttempt else { return }
        nextAttempt = now.addingTimeInterval(10)
        var st = stat()
        guard stat(socket.path, &st) == 0, st.st_mode & S_IFMT == S_IFSOCK,
              st.st_uid == getuid(), st.st_mode & 0o077 == 0 else { return }
        let endpoint = socket.resolvingSymlinksInPath()
        guard stat(endpoint.deletingLastPathComponent().path, &st) == 0,
              st.st_uid == getuid(), st.st_mode & 0o022 == 0 else { return }

        let upgrade = NWProtocolFramer.Options(definition: NWProtocolFramer.Definition(implementation: UnixWebSocketUpgrade.self))
        let web = NWProtocolWebSocket.Options()
        web.autoReplyPing = true
        web.skipHandshake = true
        web.maximumMessageSize = 1024 * 1024
        let parameters = NWParameters.tcp
        parameters.defaultProtocolStack.applicationProtocols = [web, upgrade]
        let client = NWConnection(to: .unix(path: endpoint.path), using: parameters)
        connection = client
        deadline = now.addingTimeInterval(6)
        client.stateUpdateHandler = { [weak self, weak client] state in
            MainActor.assumeIsolated {
                guard let self, let client, self.connection === client else { return }
                switch state {
                case .ready:
                    self.send("initialize", id: 1, params: [
                        "clientInfo": ["name": "aris_monitor", "version": Bundle.main.object(forInfoDictionaryKey: "CFBundleShortVersionString") as? String ?? "1.2"],
                        "capabilities": ["optOutNotificationMethods": ["thread/started", "item/started", "item/completed"]]
                    ])
                    self.receive(client)
                case .failed, .cancelled, .waiting: self.stop()
                default: break
                }
            }
        }
        client.start(queue: .main)
    }

    func stop() {
        connection?.cancel()
        connection = nil
        initialized = false
        syncing = false
        reads.removeAll()
        nextAttempt = Date().addingTimeInterval(10)
        if !states.isEmpty {
            states.removeAll()
            changed?()
        }
    }

    private func send(_ method: String, id: Int? = nil, params: [String: Any] = [:]) {
        var msg: [String: Any] = ["method": method, "params": params]
        msg["id"] = id
        guard let data = try? JSONSerialization.data(withJSONObject: msg) else { return }
        let context = NWConnection.ContentContext(identifier: method,
            metadata: [NWProtocolWebSocket.Metadata(opcode: .text)])
        connection?.send(content: data, contentContext: context, isComplete: true, completion: .idempotent)
    }

    private func sync() {
        syncing = true
        deadline = Date().addingTimeInterval(6)
        nextSync = Date().addingTimeInterval(45)
        send("thread/loaded/list", id: 2)
    }

    private func receive(_ client: NWConnection) {
        client.receiveMessage { [weak self, weak client] data, context, _, error in
            MainActor.assumeIsolated {
                guard let self, let client, self.connection === client else { return }
                let meta = context?.protocolMetadata(definition: NWProtocolWebSocket.definition) as? NWProtocolWebSocket.Metadata
                guard error == nil, meta?.opcode != .close, let data else { self.stop(); return }
                if meta?.opcode == .text { self.handle(data) }
                if self.connection === client { self.receive(client) }
            }
        }
    }

    private struct Message: Decodable {
        struct Status: Decodable {
            let type: String
            let activeFlags: [String]?
            var live: LiveState? {
                guard type == "active", let activeFlags else { return nil }
                if activeFlags.contains("waitingOnApproval") { return .waiting }
                if activeFlags.contains("waitingOnUserInput") { return .input }
                return .active
            }
        }
        struct Params: Decodable { let threadId: String; let status: Status }
        struct Thread: Decodable { let id: String; let status: Status }
        struct Result: Decodable {
            let codexHome: String?
            let data: [String]?
            let thread: Thread?
        }
        let id: Int?
        let method: String?
        let params: Params?
        let result: Result?
    }

    private func handle(_ data: Data) {
        guard let msg = try? JSONDecoder().decode(Message.self, from: data) else { return }
        let old = states
        defer {
            if ready { deadline = .distantFuture }
            if states != old { changed?() }
        }
        if let method = msg.method {
            guard initialized, method == "thread/status/changed", let p = msg.params,
                  UUID(uuidString: p.threadId) != nil else { return }
            // A later notification wins over a metadata read still in flight.
            reads = reads.filter { $0.value != p.threadId }
            states[p.threadId] = p.status.live
        } else if msg.id == 1, !initialized {
            guard let path = msg.result?.codexHome, path.hasPrefix("/"),
                  URL(fileURLWithPath: path).resolvingSymlinksInPath().path == home.resolvingSymlinksInPath().path
            else { stop(); return }
            initialized = true
            send("initialized")
            sync()
        } else if msg.id == 2, initialized, syncing {
            guard let ids = msg.result?.data else { stop(); return }
            syncing = false
            let loaded = Set(ids)
            states = states.filter { loaded.contains($0.key) }
            for id in loaded.intersection(candidates) where UUID(uuidString: id) != nil {
                serial += 1
                reads[serial] = id
                send("thread/read", id: serial, params: ["threadId": id, "includeTurns": false])
            }
        } else if let id = msg.id, let expected = reads.removeValue(forKey: id) {
            guard let thread = msg.result?.thread, thread.id == expected else {
                states.removeValue(forKey: expected)
                return
            }
            states[thread.id] = thread.status.live
        }
    }
}
