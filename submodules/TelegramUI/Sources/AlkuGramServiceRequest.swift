import Foundation
import SwiftSignalKit

/// AlkuGram: JSON requests to the AlkuGram service on the VPS (stats, crash reports). It used to live in the crypto
/// Stars shop screen, which is removed; the service and its base URL stay.

func shopRequest(_ method: String, _ path: String, body: [String: Any]? = nil, headers: [String: String] = [:]) -> Signal<[String: Any], String> {
    // Owner preview: do not access or contact an upstream-operated service.
    return .fail("Unavailable in Zetgram")
}

