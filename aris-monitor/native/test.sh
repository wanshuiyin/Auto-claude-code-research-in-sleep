#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p build
xcrun swiftc -swift-version 6 -warnings-as-errors Permission.swift Projects.swift Scanner.swift Summary.swift ScannerTests.swift -o build/scanner-tests
build/scanner-tests
if [[ "${1:-}" == --views ]]; then
    xcrun swiftc -D RENDER_TEST -swift-version 6 -warnings-as-errors Permission.swift Projects.swift Scanner.swift Summary.swift Panel.swift \
        Widget/Widget.swift ViewTests.swift -o build/view-tests
    build/view-tests
fi
if [[ "${1:-}" == --approvals ]]; then
    xcrun swiftc -swift-version 6 -warnings-as-errors Permission.swift Projects.swift Scanner.swift Summary.swift \
        UnixWebSocket.swift LiveStatus.swift LiveStatusTests.swift -o build/live-status-tests
    "${PYTHON:-python3}" -B approval_flow.py "${2:?Pass path to the Codex binary}" "${3:-build/ARIS Monitor.app}"
fi
