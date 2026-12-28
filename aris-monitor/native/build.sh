#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
app="build/ARIS Monitor.app"
contents="$app/Contents"
widget="$contents/PlugIns/ARISWidget.appex"
mkdir -p "$contents/Helpers" "$contents/MacOS" "$contents/Resources" "$widget/Contents/MacOS"
cp Info.plist "$contents/"
cp Widget/Info.plist "$widget/Contents/"
mkdir -p build/ARIS.iconset
xcrun swift Icon.swift
iconutil -c icns build/ARIS.iconset -o "$contents/Resources/ARIS.icns"
cp Codex.sql ../focus-tty.sh "$contents/Resources/"
flags=(-target "$(uname -m)-apple-macos14.0" -swift-version 6 -warnings-as-errors -O -whole-module-optimization)
xcrun swiftc "${flags[@]}" Permission.swift Hook.swift -o "$contents/Helpers/ARISPermission"
codesign --force --sign - "$contents/Helpers/ARISPermission"
xcrun swiftc "${flags[@]}" Permission.swift Projects.swift Scanner.swift Summary.swift Panel.swift UnixWebSocket.swift LiveStatus.swift App.swift -o "$contents/MacOS/ARISMonitor"
# macOS launches .appex through Foundation's XPC entry point, even for @main widgets.
xcrun swiftc "${flags[@]}" -application-extension -parse-as-library Summary.swift Widget/Widget.swift \
    -Xlinker -e -Xlinker _NSExtensionMain -o "$widget/Contents/MacOS/ARISWidget"
codesign --force --sign - --entitlements Widget/Widget.entitlements "$widget"
codesign --force --sign - "$app"
codesign --verify --deep --strict "$app"
echo "Built $app"
