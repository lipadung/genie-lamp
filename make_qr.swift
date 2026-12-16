// 주소를 QR 이미지로 저장합니다: swift make_qr.swift <주소> <파일.png>
import Foundation
import CoreImage
let url = CommandLine.arguments[1], out = CommandLine.arguments[2]
let filter = CIFilter(name: "CIQRCodeGenerator")!
filter.setValue(url.data(using: .utf8)!, forKey: "inputMessage")
filter.setValue("M", forKey: "inputCorrectionLevel")
let code = filter.outputImage!.transformed(by: CGAffineTransform(scaleX: 32, y: 32))
let image = code.composited(over: CIImage(color: .white).cropped(to: code.extent.insetBy(dx: -128, dy: -128)))
try! CIContext().writePNGRepresentation(of: image, to: URL(fileURLWithPath: out), format: .RGBA8, colorSpace: CGColorSpace(name: CGColorSpace.sRGB)!)
