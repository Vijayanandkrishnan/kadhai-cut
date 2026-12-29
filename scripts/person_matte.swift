// person_matte in.mp4 outDir startFrame endFrame [step] : one grey PNG person matte per frame, or every step-th frame (Apple Vision, on this Mac).
import Vision; import AVFoundation; import CoreImage; import ImageIO
let a = CommandLine.arguments, first = Int(a[3])!, last = Int(a[4])!, step = a.count > 5 ? max(1, Int(a[5])!) : 1
let asset = AVURLAsset(url: URL(fileURLWithPath: a[1])), track = asset.tracks(withMediaType: .video)[0]
let reader = try! AVAssetReader(asset: asset)
reader.timeRange = CMTimeRange(start: CMTime(value: Int64(first), timescale: 30), end: CMTime(value: Int64(last), timescale: 30))
let out = AVAssetReaderTrackOutput(track: track, outputSettings: [kCVPixelBufferPixelFormatTypeKey as String: kCVPixelFormatType_32BGRA])
reader.add(out); reader.startReading()
let req = VNGeneratePersonSegmentationRequest(); req.qualityLevel = .accurate; req.outputPixelFormat = kCVPixelFormatType_OneComponent8
let seq = VNSequenceRequestHandler(), ctx = CIContext()
while let s = out.copyNextSampleBuffer(), let px = CMSampleBufferGetImageBuffer(s) {
  let n = Int((CMTimeGetSeconds(CMSampleBufferGetPresentationTimeStamp(s)) * 30).rounded())
  if (n - first) % step != 0 { continue }
  autoreleasepool {
    try! seq.perform([req], on: px)
    let img = CIImage(cvPixelBuffer: req.results!.first!.pixelBuffer)
    try! ctx.writePNGRepresentation(of: img, to: URL(fileURLWithPath: String(format: "%@/%05d.png", a[2], n)), format: .L8, colorSpace: CGColorSpace(name: CGColorSpace.linearGray)!)
  }
}
