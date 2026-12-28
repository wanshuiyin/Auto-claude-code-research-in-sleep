import Foundation
import CryptoKit
import Network

// A Unix-domain endpoint has no HTTP host. Supply localhost for the upgrade,
// then let Network.framework handle masking, framing, pings, and fragmentation.
final class UnixWebSocketUpgrade: NWProtocolFramerImplementation {
    static var label: String { "ARIS local WebSocket upgrade" }
    private let key = Data((0..<16).map { _ in UInt8.random(in: 0...255) }).base64EncodedString()
    required init(framer: NWProtocolFramer.Instance) {}
    func start(framer: NWProtocolFramer.Instance) -> NWProtocolFramer.StartResult {
        let request = "GET / HTTP/1.1\r\nHost: localhost\r\nConnection: Upgrade\r\nUpgrade: websocket\r\n" +
            "Sec-WebSocket-Key: \(key)\r\nSec-WebSocket-Version: 13\r\n\r\n"
        framer.writeOutput(data: Data(request.utf8))
        return .willMarkReady
    }
    func handleInput(framer: NWProtocolFramer.Instance) -> Int {
        var header: String?
        var length = 0
        let limit = 8192
        _ = framer.parseInput(minimumIncompleteLength: 1, maximumLength: limit) { bytes, _ in
            guard let bytes else { return 0 }
            length = bytes.count
            let data = Data(bytes)
            guard let end = data.range(of: Data("\r\n\r\n".utf8))?.upperBound else { return 0 }
            header = String(decoding: data.prefix(end), as: UTF8.self)
            return end
        }
        if header == nil && length < limit { return length + 1 }
        let challenge = Data((key + "258EAFA5-E914-47DA-95CA-C5AB0DC85B11").utf8)
        let expected = Data(Insecure.SHA1.hash(data: challenge)).base64EncodedString()
        let lines = header?.components(separatedBy: "\r\n") ?? []
        guard lines.first?.hasPrefix("HTTP/1.1 101 ") == true,
              lines.contains(where: { line in
                  line.lowercased().hasPrefix("sec-websocket-accept:") &&
                  line.dropFirst(21).trimmingCharacters(in: .whitespaces) == expected
              }) else {
            framer.markFailed(error: .posix(.EPROTO))
            return 0
        }
        framer.passThroughInput()
        framer.passThroughOutput()
        framer.markReady()
        return 0
    }
    func handleOutput(framer: NWProtocolFramer.Instance, message: NWProtocolFramer.Message,
                      messageLength: Int, isComplete: Bool) {
        try? framer.writeOutputNoCopy(length: messageLength)
    }
    func wakeup(framer: NWProtocolFramer.Instance) {}
    func stop(framer: NWProtocolFramer.Instance) -> Bool { true }
    func cleanup(framer: NWProtocolFramer.Instance) {}
}
