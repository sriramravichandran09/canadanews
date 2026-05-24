// swift-tools-version: 5.10
import PackageDescription

let package = Package(
    name: "CanBrief",
    platforms: [.iOS(.v17)],
    products: [
        .library(name: "CanBrief", targets: ["CanBrief"])
    ],
    targets: [
        .target(
            name: "CanBrief",
            path: "Sources/CanBrief",
            resources: [.process("Resources")]
        ),
        .testTarget(
            name: "CanBriefTests",
            dependencies: ["CanBrief"],
            path: "Tests/CanBriefTests"
        )
    ]
)
