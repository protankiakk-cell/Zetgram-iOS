import Foundation
import CryptoKit
import SwiftSignalKit
import TelegramCore
import TelegramUIPreferences

/// AlkuGram: anonymously collects the registration months Telegram shows for users (peer settings of new chats with
/// non-contacts and of a non-contact's full info) to refine the ID → date estimate in profiles, and pulls back the
/// aggregate the AlkuGram service builds from everyone's reports (`/v1/regdates`, alkugram_shop.py).
///
/// What leaves the device: the user ID rounded down to 100 000 and "YYYY-MM", plus a hash of this install's random id
/// (so one device cannot inflate a month). Never the account's own ID, names, usernames or phone numbers. Each
/// (bucket, month) pair is sent once. Off with Settings ▸ AlkuGram ▸ Privacy ▸ "Refine Registration Dates".
final class AlkuGramRegistrationCollector {
    static let shared = AlkuGramRegistrationCollector()

    private static let bucketSize: Int64 = 100_000
    private static let sentKey = "alkugram.regdates.sent"
    private static let maxSent = 5000
    private static let maxPending = 500
    private static let flushBatch = 25
    private static let flushDelay: Double = 60.0
    private static let anchorsRefreshInterval: Double = 12 * 60 * 60
    private static let anchorsCheckKey = "alkugram.regdates.anchorsChecked"

    private let queue = Queue(name: "org.alkugram.regdates")
    private var pending: [String: (bucket: Int64, month: String)] = [:]
    private var sent: [String]
    private var sentSet: Set<String>
    private var sending = false
    private var flushTimer: SwiftSignalKit.Timer?
    private let sendDisposable = MetaDisposable()
    private let anchorsDisposable = MetaDisposable()

    private init() {
        self.sent = UserDefaults.standard.stringArray(forKey: AlkuGramRegistrationCollector.sentKey) ?? []
        self.sentSet = Set(self.sent)
    }

    func setup() {
        // Owner preview: do not access or contact an upstream-operated service.
    }

    private static var reporter: String {
        let digest = SHA256.hash(data: Data(("alkugram-regdates:" + AlkuGramStatsPinger.installId).utf8))
        return digest.prefix(16).map { String(format: "%02x", $0) }.joined()
    }

    /// "MM.YYYY" → "YYYY-MM".
    private static func normalizedMonth(_ value: String) -> String? {
        let components = value.components(separatedBy: ".")
        guard components.count == 2, let month = Int(components[0]), let year = Int(components[1]), month >= 1, month <= 12, year >= 2013, year <= 2100 else {
            return nil
        }
        return String(format: "%04d-%02d", year, month)
    }

    private func record(userId: Int64, month: String) {
        // Owner preview: do not access or contact an upstream-operated service.
    }

    private func flush() {
        // Owner preview: do not access or contact an upstream-operated service.
    }

    /// Downloads the collected anchors at most every 12 hours; `AlkuGramRegistrationEstimate` merges them.
    func refreshAnchorsIfNeeded() {
        // Owner preview: do not access or contact an upstream-operated service.
    }
}
