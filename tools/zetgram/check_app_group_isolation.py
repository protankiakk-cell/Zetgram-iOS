"""Source guard for exact App Group isolation; not an iOS runtime test."""
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[2]
FILES = {
    "group": "submodules/TelegramUIPreferences/Sources/AlkuGramAppGroup.swift",
    "app": "submodules/TelegramUI/Sources/AppDelegate.swift",
    "extension": "Telegram/NotificationService/Sources/NotificationService.swift",
}

def verify(files):
    app, extension, group = (files[key] for key in ("app", "extension", "group"))
    forbidden = ("fallbackGroupUrl", "moveDataIfNeeded", "profileGroups()", "diagnostics.appGroupMove")
    for token in forbidden:
        assert all(token not in src for src in files.values()), "unsafe legacy group selection: " + token
    assert "return lookup(\"group.\\(baseBundleId)\")" in group, "group lookup must be exact"
    assert "FileManager.default.containerURL(forSecurityApplicationGroupIdentifier: identifier)" in group
    assert group.count("containerURL(forSecurityApplicationGroupIdentifier:") == 1, "unreviewed group lookup"
    assert "guard !baseBundleId.isEmpty, !baseBundleId.contains(\"*\") else" in group
    assert "let realAppGroupUrl = AlkuGramAppGroup.dataGroupUrl(baseBundleId: baseAppBundleId)" in app
    assert "let maybeAppGroupUrl = realAppGroupUrl ?? libraryUrl" in app, "main must use own Library if no exact group"
    assert re.search(r"if realAppGroupUrl != nil\s*\{\s*performAppGroupUpgrades", app), "never run group migration in private Library"
    target = "guard let appGroupUrl = AlkuGramAppGroup.dataGroupUrl(baseBundleId: baseAppBundleId) else {"
    assert target in extension, "extension must fail closed if exact App Group is absent"
    assert extension.index(target) < extension.index("try! PasscodeEnvironment.shared.configure"), "group entitlement must be checked before extension initialization"
    assert "noteExtensionRun(\"received, account data opened\", baseBundleId: baseAppBundleId)" in extension
    assert "AlkuGramAppGroup.noteExtensionRun(stage, baseBundleId: String(bundleId[..<range.lowerBound]))" in extension
    assert "func noteExtensionRun(_ stage: String, baseBundleId: String)" in group
    assert "guard let groupUrl = dataGroupUrl(baseBundleId: baseBundleId) else" in group
    assert "func noteExtensionRun(_ stage: String, groupUrl:" not in group
    assert "fileManager.moveItem" not in group and "withData.first" not in group
    assert "extensionGrantsExactGroup(_ expected: String)" in group
    print("PASS: exact App Group isolation; main Library fallback; extension fails closed; no foreign container migration or diagnostics.")

if __name__ == "__main__":
    verify({key: (ROOT / path).read_text("utf-8") for key, path in FILES.items()})
