import AppKit

// Draw the same pulse mark at each macOS icon size without an asset catalog.
for size in [16, 32, 128, 256, 512] {
    for scale in [1, 2] {
        let pixels = size * scale
        let canvas = NSBitmapImageRep(bitmapDataPlanes: nil, pixelsWide: pixels, pixelsHigh: pixels,
                                      bitsPerSample: 8, samplesPerPixel: 4, hasAlpha: true, isPlanar: false,
                                      colorSpaceName: .deviceRGB, bytesPerRow: 0, bitsPerPixel: 0)!
        NSGraphicsContext.saveGraphicsState()
        NSGraphicsContext.current = NSGraphicsContext(bitmapImageRep: canvas)
        let scaleFactor = CGFloat(pixels) / 1024
        NSGraphicsContext.current?.cgContext.scaleBy(x: scaleFactor, y: scaleFactor)
        let outline = NSBezierPath(roundedRect: NSRect(x: 94, y: 94, width: 836, height: 836),
                                   xRadius: 193, yRadius: 193)
        NSColor(srgbRed: 0.075, green: 0.126, blue: 0.166, alpha: 1).setFill()
        outline.fill()
        let mark = NSBezierPath()
        mark.lineWidth = 62
        mark.lineCapStyle = .round
        mark.lineJoinStyle = .round
        mark.move(to: NSPoint(x: 218, y: 498))
        for (x, y) in [(345,498), (450,735), (573,298), (660,512), (804,512)] {
            mark.line(to: NSPoint(x: x, y: y))
        }
        NSColor(srgbRed: 0.38, green: 0.95, blue: 0.79, alpha: 1).setStroke()
        mark.stroke()
        NSGraphicsContext.restoreGraphicsState()
        let suffix = scale == 2 ? "@2x" : ""
        let file = URL(fileURLWithPath: "build/ARIS.iconset/icon_\(size)x\(size)\(suffix).png")
        try canvas.representation(using: .png, properties: [:])!.write(to: file)
    }
}
