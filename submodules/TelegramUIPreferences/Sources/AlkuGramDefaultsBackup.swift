import Foundation
import UIKit

/// Zetgram backs up only a small scalar allowlist of local UI preferences, for
/// personal-team installs where UserDefaults may occasionally be unavailable.
/// No credentials, account IDs, push tokens, private keys, text or arbitrary dictionaries.
/// The standard app UserDefaults remains the primary store.
public enum AlkuGramDefaultsBackup {
    private static let markerKey = "zetgram.uiSettingsBackupV2"
    private static let queue = DispatchQueue(label: "org.zetgram.ui-settings-backup")
    private static var started = false
    private static var pendingSave = false
    private static var lastSaved: NSDictionary?

    private static let allowedUIKeys: Set<String> = [
        "alkugram.unreadCountOnAvatars", "alkugram.showSecondsInTime", "alkugram.showEditedMark",
        "alkugram.hideGroupAvatars", "alkugram.chatAvatarStories", "alkugram.chatAvatarStoriesOpen",
        "alkugram.hideStories", "alkugram.hideAllChatsFolder", "alkugram.buttonContextMenu",
        "alkugram.islandStyle", "alkugram.islandCaption", "alkugram.hideExpiredSubscriptions",
        "alkugram.showMessageIds", "alkugram.showProfileIdRow", "alkugram.hideTabBarSearch",
        "alkugram.disableBotWidgets", "alkugram.mentionInlineBotsLimit", "alkugram.longTextMode",
        "alkugram.unreadButtonMode", "alkugram.transferSpeed"
    ]

    private static var backupUrl: URL? {
        guard let base = FileManager.default.urls(for: .applicationSupportDirectory, in: .userDomainMask).first else { return nil }
        return base.appendingPathComponent("ZetgramUIBackup", isDirectory: true)
            .appendingPathComponent("ui-preferences-v2.plist")
    }

    private static func isBackedUp(_ key: String, value: Any) -> Bool {
        guard allowedUIKeys.contains(key), let number = value as? NSNumber else {
            return false
        }
        return number.doubleValue.isFinite && abs(number.doubleValue) <= 1000000
    }

    private static func currentValues() -> [String: Any] {
        let defaults = UserDefaults.standard
        var values: [String: Any] = [:]
        for key in allowedUIKeys {
            if let value = defaults.object(forKey: key), isBackedUp(key, value: value) {
                values[key] = value
            }
        }
        return values
    }

    /// Never read the old broad backup files or restore already-persisted preferences.
    @discardableResult
    public static func restoreIfNeeded() -> Bool {
        let defaults = UserDefaults.standard
        guard defaults.object(forKey: markerKey) == nil,
              let url = backupUrl, let data = try? Data(contentsOf: url), data.count <= 65536,
              let values = (try? PropertyListSerialization.propertyList(from: data, options: [], format: nil)) as? [String: Any] else {
            return false
        }
        let existing = defaults.persistentDomain(forName: Bundle.main.bundleIdentifier ?? "") ?? [:]
        var restored = false
        for (key, value) in values where isBackedUp(key, value: value) && existing[key] == nil {
            defaults.set(value, forKey: key)
            restored = true
        }
        return restored
    }

    public static func start() {
        let wasStarted: Bool = queue.sync {
            let value = started
            started = true
            return value
        }
        guard !wasStarted else { return }
        UserDefaults.standard.set(true, forKey: markerKey)
        NotificationCenter.default.addObserver(forName: UserDefaults.didChangeNotification, object: nil, queue: nil, using: { _ in
            scheduleSave()
        })
        for name in [UIApplication.didEnterBackgroundNotification, UIApplication.willTerminateNotification] {
            NotificationCenter.default.addObserver(forName: name, object: nil, queue: nil, using: { _ in saveNow() })
        }
        saveNow()
    }

    private static func scheduleSave() {
        queue.async {
            if pendingSave { return }
            pendingSave = true
            queue.asyncAfter(deadline: .now() + 1.0) {
                pendingSave = false
                save(currentValues())
            }
        }
    }

    private static func saveNow() {
        let values = currentValues()
        queue.sync { save(values) }
    }

    /// Only one protected file in the private application sandbox, excluded from system backup.
    private static func save(_ values: [String: Any]) {
        let allowed = values.filter { isBackedUp($0.key, value: $0.value) }
        guard let url = backupUrl else { return }
        let dictionary = allowed as NSDictionary
        if let lastSaved, lastSaved.isEqual(dictionary) { return }
        guard let data = try? PropertyListSerialization.data(fromPropertyList: allowed, format: .binary, options: 0) else { return }
        do {
            var directory = url.deletingLastPathComponent()
            try FileManager.default.createDirectory(at: directory, withIntermediateDirectories: true, attributes: [.protectionKey: FileProtectionType.complete])
            var exclusion = URLResourceValues()
            exclusion.isExcludedFromBackup = true
            try directory.setResourceValues(exclusion)
            try data.write(to: url, options: [.atomic, .completeFileProtection])
            var protectedUrl = url
            try protectedUrl.setResourceValues(exclusion)
            lastSaved = dictionary
        } catch {
            // A locked device or unsupported signing may defer this optional local backup.
            // Standard UserDefaults remains intact; no private data or filesystem paths are logged.
        }
    }
}
