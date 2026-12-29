// Lift the main subject out of a photo with macOS Vision (built in, free) and save a trimmed transparent PNG.
// swiftc -O scripts/cutout.swift -o scripts/cutout && scripts/cutout in.jpg out.png [--all]
// Keeps only the largest subject (--all keeps every one). Refuses a photo whose subject is cut off by the photo's
// edge (a half elephant, a head without a chin), because that becomes a half sticker. Exit codes: 0 ok, 2 no subject,
// 3 subject cut off at an edge, 4 subject too small. The last line printed is JSON describing the result.
import Foundation
import Vision
import CoreImage
import AppKit

let args = CommandLine.arguments
guard args.count >= 3 else { print("usage: cutout in out [--all]"); exit(1) }
let keepAll = args.contains("--all")
let inURL = URL(fileURLWithPath: args[1]), outURL = URL(fileURLWithPath: args[2])
guard let ci = CIImage(contentsOf: inURL, options: [.applyOrientationProperty: true]) else { print("cannot read"); exit(1) }
let handler = VNImageRequestHandler(ciImage: ci)
let req = VNGenerateForegroundInstanceMaskRequest()
try handler.perform([req])
guard let obs = req.results?.first, !obs.allInstances.isEmpty else { print("{\"ok\":false,\"reason\":\"no subject\"}"); exit(2) }

// Size of every instance, from the label map (0 = background).
let labels = obs.instanceMask
CVPixelBufferLockBaseAddress(labels, .readOnly)
let lw = CVPixelBufferGetWidth(labels), lh = CVPixelBufferGetHeight(labels), stride = CVPixelBufferGetBytesPerRow(labels)
let base = CVPixelBufferGetBaseAddress(labels)!.assumingMemoryBound(to: UInt8.self)
var area = [Int: Int](), box = [Int: (Int, Int, Int, Int)]()
for y in 0..<lh { for x in 0..<lw {
  let v = Int(base[y * stride + x]); if v == 0 { continue }
  area[v, default: 0] += 1
  let b = box[v] ?? (x, y, x, y); box[v] = (min(b.0, x), min(b.1, y), max(b.2, x), max(b.3, y))
}}
CVPixelBufferUnlockBaseAddress(labels, .readOnly)
let ranked = area.sorted { $0.value > $1.value }
let chosen = keepAll ? IndexSet(obs.allInstances) : IndexSet(integer: ranked[0].key)

// Bounding box of the chosen subject, and whether it touches the photo's edge (2% margin).
var x0 = lw, y0 = lh, x1 = 0, y1 = 0
for i in chosen { if let b = box[i] { x0 = min(x0, b.0); y0 = min(y0, b.1); x1 = max(x1, b.2); y1 = max(y1, b.3) } }
let mx = max(2, lw / 50), my = max(2, lh / 50)
var edges = [String]()
if x0 <= mx { edges.append("left") }; if x1 >= lw - 1 - mx { edges.append("right") }
if y0 <= my { edges.append("top") }; if y1 >= lh - 1 - my { edges.append("bottom") }
let share = Double(chosen.reduce(0) { $0 + (area[$1] ?? 0) }) / Double(lw * lh)
let others = ranked.dropFirst().filter { Double($0.value) > 0.15 * Double(ranked[0].value) }.count
let info = "\"share\":\(String(format: "%.3f", share)),\"edges\":[\(edges.map { "\"\($0)\"" }.joined(separator: ","))],\"others\":\(keepAll ? 0 : others)"
if !edges.isEmpty { print("{\"ok\":false,\"reason\":\"subject cut off at the photo's \(edges.joined(separator: " and ")) edge\",\(info)}"); exit(3) }
if share < 0.02 { print("{\"ok\":false,\"reason\":\"subject too small\",\(info)}"); exit(4) }

let buf = try obs.generateMaskedImage(ofInstances: chosen, from: handler, croppedToInstancesExtent: true)
let outCI = CIImage(cvPixelBuffer: buf)
try CIContext().writePNGRepresentation(of: outCI, to: outURL, format: .RGBA8, colorSpace: CGColorSpace(name: CGColorSpace.sRGB)!)
print("{\"ok\":true,\"w\":\(Int(outCI.extent.width)),\"h\":\(Int(outCI.extent.height)),\(info)}")
