import Foundation

// 1. Configuration
let imagePath = "/path/to/shimboot_snappy.bin"
let targetDisk = "/dev/disk2" // WARNING: Change this to your actual USB drive identifier!

func flashUSB() {
    print("⚠️ WARNING: This will erase \(targetDisk). Proceeding in 5 seconds...")
    sleep(5)
    
    let process = Process()
    // Using 'dd' to write the raw image
    process.executableURL = URL(fileURLWithPath: "/bin/dd")
    process.arguments = [
        "if=\(imagePath)",
        "of=\(targetDisk)",
        "bs=4m"
    ]
    
    // 'dd' requires root privileges (sudo)
    // The script must be run with sudo for this to work.
    
    let pipe = Pipe()
    process.standardOutput = pipe
    process.standardError = pipe
    
    do {
        print("Starting flash process...")
        try process.run()
        process.waitUntilExit()
        
        if process.terminationStatus == 0 {
            print("✅ Flash complete!")
            // Force macOS to re-read the new partition table
            let syncProcess = Process()
            syncProcess.executableURL = URL(fileURLWithPath: "/bin/sync")
            try syncProcess.run()
            syncProcess.waitUntilExit()
            print("Drive synced and ready.")
        } else {
            print("❌ Flash failed with exit code: \(process.terminationStatus)")
        }
    } catch {
        print("❌ Failed to run dd: \(error)")
    }
}

flashUSB()
