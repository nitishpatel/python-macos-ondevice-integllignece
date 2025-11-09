// swift-tools-version: 5.10
import PackageDescription

let package = Package(
    name: "python-macos-ondevice-intelligence",
    targets: [
        .executableTarget(
            name: "python-macos-ondevice-intelligence",
            path: "Sources"
        )
    ]
)
