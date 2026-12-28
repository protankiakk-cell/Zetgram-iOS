import Foundation

/// Only the app's exact, bundle-specific App Group can contain its shared state.
/// Personal-team preview installs without that entitlement use their private Library.
/// Extensions have no fallback to another provisioned group.
public enum AlkuGramAppGroup {
    private static let extensionRunFileName = "alkugram-extension-last-run"

    // A lookup injection is limited to tests of the naming/selection policy.
    static func exactDataGroupUrl(baseBundleId: String, lookup: (String) -> URL?) -> URL? {
        guard !baseBundleId.isEmpty, !baseBundleId.contains("*") else {
            return nil
        }
        return lookup("group.\(baseBundleId)")
    }

    public static func dataGroupUrl(baseBundleId: String) -> URL? {
        return exactDataGroupUrl(baseBundleId: baseBundleId, lookup: { identifier in
            FileManager.default.containerURL(forSecurityApplicationGroupIdentifier: identifier)
        })
    }

    /// Keep only a local extension status in the exact shared container.
    public static func noteExtensionRun(_ stage: String, baseBundleId: String) {
        guard let groupUrl = dataGroupUrl(baseBundleId: baseBundleId) else {
            return
        }
        let formatter = ISO8601DateFormatter()
        let line = "\(formatter.string(from: Date())) \(stage)"
        try? line.write(to: groupUrl.appendingPathComponent(extensionRunFileName), atomically: true, encoding: .utf8)
    }

    /// Read whether the extension profile grants this exact identifier. Never open another group's container.
    private static func extensionGrantsExactGroup(_ expected: String) -> Bool? {
        guard let plugins = Bundle.main.builtInPlugInsURL, let names = try? FileManager.default.contentsOfDirectory(atPath: plugins.path), let name = names.first(where: { $0.hasPrefix("NotificationService") }) else {
            return nil
        }
        let profileUrl = plugins.appendingPathComponent(name).appendingPathComponent("embedded.mobileprovision")
        guard let data = try? Data(contentsOf: profileUrl), let start = data.range(of: Data("<?xml".utf8)), let end = data.range(of: Data("</plist>".utf8), in: start.lowerBound ..< data.endIndex) else {
            return nil
        }
        guard let plist = (try? PropertyListSerialization.propertyList(from: data.subdata(in: start.lowerBound ..< end.upperBound), options: [], format: nil)) as? [String: Any], let entitlements = plist["Entitlements"] as? [String: Any] else {
            return nil
        }
        return (entitlements["com.apple.security.application-groups"] as? [String] ?? []).contains(expected)
    }

    public static func describe(baseBundleId: String) -> [String] {
        let groupUrl = dataGroupUrl(baseBundleId: baseBundleId)
        var lines = ["storage \(groupUrl != nil ? "exact app group" : "private Library (no extension access)")"]
        if let granted = extensionGrantsExactGroup("group.\(baseBundleId)") {
            lines.append("extension exact group granted \(granted ? "yes" : "NO")")
        } else {
            lines.append("extension profile unavailable")
        }
        var lastRun = "never"
        if let groupUrl, let text = try? String(contentsOf: groupUrl.appendingPathComponent(extensionRunFileName), encoding: .utf8) {
            lastRun = text.trimmingCharacters(in: .whitespacesAndNewlines)
        }
        lines.append("extension last push \(lastRun)")
        return lines
    }
}
