import Foundation
import MachO
import UIKit
import SwiftSignalKit
import TelegramUIPreferences

/// AlkuGram: crash reports for the admin panel. A crash (fatal signal or uncaught Objective-C exception)
/// is written to a file in Caches right when it happens; on the next launch the report is sent to the
/// AlkuGram service (/v1/crash) and deleted. Reports carry the random install id, build, iOS and device
/// model — no messages, contacts or account data.
///
/// The signal handler only uses async-signal-safe calls (open/write/backtrace_symbols_fd): everything
/// it writes is prepared in advance as C strings.
private var crashFilePath: UnsafeMutablePointer<CChar>?
private var crashHeader: UnsafeMutablePointer<CChar>?
private var crashHeaderLength: Int = 0
private var crashFrames: UnsafeMutablePointer<UnsafeMutableRawPointer?>?
private let crashFrameCapacity: Int32 = 128
private var crashHandlingInProgress: Int32 = 0

private let crashSignals: [Int32] = [SIGSEGV, SIGBUS, SIGILL, SIGFPE, SIGTRAP, SIGABRT]

private func crashWrite(_ fd: Int32, _ text: UnsafePointer<CChar>) {
    _ = write(fd, text, strlen(text))
}

private func crashWriteSignalName(_ fd: Int32, _ signal: Int32) {
    // String literals here are static C strings: no allocation inside the signal handler.
    switch signal {
    case SIGSEGV: crashWrite(fd, "SIGSEGV")
    case SIGBUS: crashWrite(fd, "SIGBUS")
    case SIGILL: crashWrite(fd, "SIGILL")
    case SIGFPE: crashWrite(fd, "SIGFPE")
    case SIGTRAP: crashWrite(fd, "SIGTRAP")
    case SIGABRT: crashWrite(fd, "SIGABRT")
    default: crashWrite(fd, "SIGNAL")
    }
}

private func crashWriteNumber(_ fd: Int32, _ value: Int) {
    var buffer: (CChar, CChar, CChar, CChar, CChar, CChar, CChar, CChar, CChar, CChar, CChar, CChar, CChar, CChar, CChar, CChar, CChar, CChar, CChar, CChar, CChar) = (0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0)
    withUnsafeMutableBytes(of: &buffer) { raw in
        let bytes = raw.bindMemory(to: CChar.self)
        var index = 19
        var number = value
        if number == 0 {
            bytes[index] = 48
            index -= 1
        }
        while number > 0 && index >= 0 {
            bytes[index] = CChar(48 + number % 10)
            number /= 10
            index -= 1
        }
        _ = write(fd, bytes.baseAddress! + index + 1, 19 - index)
    }
}

private let crashSignalHandler: @convention(c) (Int32) -> Void = { signal in
    // Only the first crashing thread writes the report.
    if OSAtomicCompareAndSwap32(0, 1, &crashHandlingInProgress), let path = crashFilePath {
        let fd = open(path, O_WRONLY | O_CREAT | O_TRUNC, 0o644)
        if fd >= 0 {
            crashWrite(fd, "kind=")
            crashWriteSignalName(fd, signal)
            crashWrite(fd, "\ntime=")
            crashWriteNumber(fd, time(nil))
            crashWrite(fd, "\n")
            if let header = crashHeader {
                _ = write(fd, header, crashHeaderLength)
            }
            crashWrite(fd, "reason=Signal ")
            crashWriteNumber(fd, Int(signal))
            crashWrite(fd, "\n--stack--\n")
            if let frames = crashFrames {
                let count = backtrace(frames, crashFrameCapacity)
                backtrace_symbols_fd(frames, count, fd)
            }
            close(fd)
        }
    }
    // Let the system finish the crash as usual.
    Darwin.signal(signal, SIG_DFL)
    raise(signal)
}

final class AlkuGramCrashReporter {
    static let shared = AlkuGramCrashReporter()

    private let uploadDisposable = MetaDisposable()

    private var fileUrl: URL? {
        return FileManager.default.urls(for: .cachesDirectory, in: .userDomainMask).first?.appendingPathComponent("alkugram-crash.txt")
    }

    /// Call as early as possible in app launch.
    func install() {
        // Owner preview: do not access or contact an upstream-operated service.
    }

    /// Sends a report left by the previous run, if any.
    func uploadPendingReport() {
        // Owner preview: do not access or contact an upstream-operated service.
    }
}
