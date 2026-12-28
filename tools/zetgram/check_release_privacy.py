"""Structural regression checks for audited iOS preview paths. Native behavior still needs device QA."""
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[2]
FILES = {
    "settings": "submodules/ChatListUI/Sources/AlkuGramSettingsController.swift",
    "crash": "submodules/DebugSettingsUI/Sources/CrashReportsController.swift",
    "voice": "submodules/TelegramUI/Components/Chat/ChatMessageInteractiveFileNode/Sources/ChatMessageInteractiveFileNode.swift",
    "icons": "submodules/SettingsUI/Sources/Themes/ThemeSettingsController.swift",
    "backup": "submodules/TelegramUIPreferences/Sources/AlkuGramDefaultsBackup.swift",
    "island": "submodules/ChatListUI/Sources/AlkuGramIslandSettingsController.swift",
    "app": "submodules/TelegramUI/Sources/AppDelegate.swift",
}
def appstore(src):
    result=[]; enabled=[True]
    for line in src.splitlines():
        tag=line.strip()
        if tag.startswith('#if '):
            assert tag in ('#if ALKUGRAM_APPSTORE','#if !ALKUGRAM_APPSTORE'),tag
            enabled.append(enabled[-1] and tag=='#if ALKUGRAM_APPSTORE')
        elif tag=='#else':
            prior=enabled.pop(); enabled.append(enabled[-1] and not prior)
        elif tag=='#endif':
            enabled.pop()
        elif enabled[-1]:
            result.append(line)
    assert enabled==[True]
    return '\n'.join(result)

def settings_ids(src, island):
    s=appstore(src); si=appstore(island)
    def cases(cls,stop):
        return re.findall(r'^    case (\w+)\s*$',s.split('enum '+cls+':',1)[1].split(stop,1)[0],re.M)
    sections=cases('AlkuGramSettingsSection','}')
    pages=cases('AlkuGramSettingsPage','var title:')
    toggles=cases('AlkuGramToggle','var keyPath:')
    tab=s.split('var section: AlkuGramSettingsSection {',1)[1].split('}',1)[0]
    bysec={v:group.split(', .') for group,v in re.findall(r'case \.(.*?):\s+return \.(\w+)',tab)}
    block=s.split('var stableId: Int32 {',1)[1].split('static func <',1)[0]
    formulas=('return section.rawValue * 100','return toggle.section.rawValue * 100 + 1 + toggle.rawValue','return section.rawValue * 100 + 99','return AlkuGramSettingsSection.island.rawValue * 100 + 1 + Int32(value)','return placement.0.rawValue * 100 + placement.1')
    assert all(f in block for f in formulas),'stableId formulas changed; update model'
    main=s.split('guard let pageSection = page.section else {',1)[1].split('return entries',1)[0]
    excluded=re.findall(r'category != \.(\w+)',main)
    shown=[p for p in pages if p not in excluded]
    cat_base=int(re.search(r'return ([\d_]+) \+ page.rawValue',block)[1].replace('_',''))
    ids=[]
    for kind,tail in re.findall(r'entries\.append\(\.(\w+)([^\n]*)',main):
        if kind=='category':
            ids += [cat_base+pages.index(p) for p in shown]
        elif kind=='footer':
            sec=re.search(r'\(\.(\w+)',tail)[1]
            ids.append(100*sections.index(sec)+99)
        else:
            ids.append(int(re.search(r'case \.'+kind+r':\s*return (-?[\d_]+)',block)[1].replace('_','')))
    results={'main':ids}
    styles=[int(x) for x in re.findall(r'^    \((\d+),',si.split('/// The style actually',1)[0],re.M)]
    placement=re.findall(r'case \.(\w+): return \(\.(\w+), (\d+)\)',s.split('private var placement:',1)[1].split('default:',1)[0])
    for page in shown:
        base=100*sections.index(page)
        results[page]=([base]+[base+1+i for i in styles] if page=='island' else [])+[base+1+toggles.index(t) for t in toggles if t in bysec[page]]+[base+int(n) for _,sec,n in placement if page==sec]+[base+99]
    return results

def verify_settings_ids(src,island):
    for page,ids in settings_ids(src,island).items():
        assert ids==sorted(set(ids)),(page,ids)


def verify(files):
    settings, crash, voice, icons, backup = (files[k] for k in ("settings", "crash", "voice", "icons", "backup"))
    main = settings.split("guard let pageSection = page.section else {", 1)[1].split("if pageSection == .island", 1)[0]
    assert "entries.append(.footer(.appearance" not in main, "main attribution must not reuse lower section footer ID"
    assert re.search(r"case \.about:\s*return 20_000", settings), "about needs dedicated ordered stable ID"
    assert main.index("entries.append(.category(category))") < main.index("entries.append(.about(")
    assert "case let .about(text):" in settings and "About Zetgram" in main and "GNU GPL v2" in main
    # Derive exact stable IDs and append order from active gate, not a fixed sequence.
    verify_settings_ids(settings, files["island"])
    assert "@AlkuHelperbot" not in (settings + crash) and "crashReportBot" not in crash
    assert "toTelegramTeam" not in crash and "Send to Telegram Team" not in crash
    assert "controller.peerSelected =" in crash and "Share Crash Log?" in crash and "self.enqueue(report, context: context, peerId: peer.id, threadId: threadId)" in crash
    assert "actions.view(pending[0])" in crash and "actions.send(pending[0]" not in crash
    assert re.search(r"func transcribe\(onDeviceOnly: Bool = false\)", voice)
    assert "guard !onDeviceOnly || useLocal else" in voice
    assert "strongSelf.transcribe(onDeviceOnly: true)" in voice
    assert "if useLocal {" in voice
    assert "strongSelf.transcribe()" in voice
    assert "currentAppIconName.set(currentAppIcon?.name ?? \"Blue\")" not in icons
    assert "currentAppIconName.set(icon.name)" not in icons
    assert "guard !isChangingAppIcon else" in icons
    assert "currentAppIconName.set(systemAppIconName())" in icons
    assert "requestSetAlternateIconName(icon.isDefault ? nil : icon.name" in icons
    assert "if icon.isPremium {" in icons and "Change App Icon" in icons
    assert ".applicationSupportDirectory" in backup and ".documentDirectory" not in backup and "containerURL(" not in backup
    assert "allowedUIKeys.contains(key)" in backup and "value as? NSNumber" in backup
    assert "isExcludedFromBackup = true" in backup and ".completeFileProtection" in backup
    assert "hasPrefix(\"alkugram\")" not in backup and 'defaults-backup.plist' not in backup
    assert not any("Logger.shared.log" in l and ("hexString(deviceToken)" in l or "credentials.token as NSData" in l) for l in files["app"].splitlines()), "push credentials must not be logged"
    print("PASS: About ordered ID, manual crash consent only, local-only automatic voice, system-verified icon selection, protected UI-only backup.")
if __name__ == "__main__":
    verify({k: (ROOT / f).read_text("utf-8") for k,f in FILES.items()})
