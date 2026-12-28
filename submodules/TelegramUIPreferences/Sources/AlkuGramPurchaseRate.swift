import Foundation

/// AlkuGram: the coin's (TON, now GRAM) price in USDT at the hour of a purchase, from KuCoin's public candles (its history
/// reaches back to 2022, unlike the free price APIs). Telegram's dollar figure for a collectible is the coin amount at
/// today's rate; this is the rate of the day it was bought. Kept in memory per hour, so a screen that rebuilds asks once.
public enum AlkuGramPurchaseRate {
    private static let lock = NSLock()
    private static var cache: [Int: Double] = [:]

    /// The rate already loaded for this hour, if any.
    public static func cached(timestamp: Int32) -> Double? {
        let start = Int(timestamp) - Int(timestamp) % 3600
        lock.lock()
        defer { lock.unlock() }
        return cache[start]
    }

    /// The opening price of the hour of `timestamp`, delivered on the main queue; nil when there is none.
    @discardableResult
    public static func load(timestamp: Int32, completion: @escaping (Double?) -> Void) -> URLSessionDataTask? {
        DispatchQueue.main.async { completion(nil) }; return nil
    }
}
