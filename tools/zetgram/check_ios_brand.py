"""Static release gates for the owner-local Zetgram iOS preview. No network, native build or credentials."""
import json, plistlib, re, struct, sys, zlib
from pathlib import Path
root = Path(__file__).resolve().parents[2]
def read(n): return (root / n).read_text(encoding="utf-8")
def check(ok, what):
    if not ok: raise SystemExit("FAIL: " + what)
def function(file, name):
    text = read(file)
    m = re.search(r"(?m)^([ \t]*)(?:(?:public|private|fileprivate|static|internal)\s+)*func " + name + r"\([^\n]*\)[^\n]*\{\s*\n", text)
    check(m is not None, name)
    body = text[m.end():]
    return body[:re.search(r"(?m)^"+m[1]+r"\}\s*$", body).start()]
icons = json.loads(read("docs/zetgram/icon-manifest.json"))
expected = {"default","bubblegum","ocean","patina","cherry","gold","chrome","white_rose"}
check({r[0] for r in icons.values()} == expected,"8 approved icon variants")
for name,(_,w,h) in icons.items():
    raw = (root / name).read_bytes()
    check(raw[:8] == b"\x89PNG\r\n\x1a\n" and struct.unpack(">II",raw[16:24])==(w,h) and raw[25]==2, name)
    off=8; idat=b""
    while off<len(raw):
        n=struct.unpack(">I",raw[off:off+4])[0];type_=raw[off+4:off+8];data=raw[off+8:off+8+n]
        check(zlib.crc32(type_+data)==struct.unpack(">I", raw[off+8+n:off+12+n])[0],name+": CRC")
        if type_==b"IDAT":idat+=data
        off+=12+n
    check(len(zlib.decompress(idat))==(3*w+1)*h, name+": RGB scanlines")
info=json.loads(read("Telegram/Telegram-iOS/Telegram.icon/icon.json"))
check(info["groups"][0]["layers"][0]["image-name"]=="Zetgram.png","current launcher icon")
delegate=read("submodules/TelegramUI/Sources/AppDelegate.swift");build=read("Telegram/BUILD")
rows=re.findall(r'PresentationAppIcon\(name: "([^"]+)", imageName: "Zetgram/([^"]+)"',delegate)
check(len(rows)==8 and {k for _,k in rows}==expected,"eight accessible picker entries")
for slot,kind in rows:
    pp=root/f"submodules/TelegramUI/Images.xcassets/Zetgram/{kind}.imageset"
    check((pp/json.loads((pp/"Contents.json").read_bytes())["images"][0]["filename"]).is_file(),slot+": picker preview")
    if kind!="default":
        check(slot in build and (root/f"Telegram/Telegram-iOS/{slot}.alticon").is_dir(),slot+": registered alternate")
for f in ["Telegram/Telegram-iOS/Info.plist","Telegram/Telegram-iOS/InfoBazel.plist","Telegram/Share/Info.plist","Telegram/NotificationService/Info.plist"]:
    plistlib.loads((root/f).read_bytes())
check(not re.search(r"<key>NSAllowsArbitraryLoads</key>\s*<true\s*/>",build),"global ATS off")
check("<string>Zetgram</string>" in build and "<string>zetgram-preview</string>" in build,"app display and scheme")
for f in (root/"Telegram/Telegram-iOS").glob("*.lproj/InfoPlist.strings"):
    data=f.read_bytes()
    text=data.decode("utf-16" if data[:2] in (b"\xff\xfe",b"\xfe\xff") else "utf-8-sig")
    check(not re.search(r'=\s*"[^"\n]*AlkuGram',text,re.I),str(f))
config=json.loads(read("build-system/zetgram-development.example.json"))
check(config["bundle_id"]=="org.zetgram.ios.preview" and config["app_specific_url_scheme"]=="zetgram-preview","preview isolation")
check(all(config[k].startswith("{!") for k in ["api_id","api_hash","team_id"]),"no bundled credentials")
about=read("submodules/ChatListUI/Sources/AlkuGramSettingsController.swift")
check("О Zetgram" in about and "About Zetgram" in about and "GNU GPL v2" in about,"legal notice")
check("ALKUGRAM_IS_APPSTORE = True" in read("build-system/alkugram_appstore.bzl"),"feature exclusion active in preview")
for key in ("ghostMode","spyMode","ignoreCopyProtection","showEditHistory","showDeletedMark","shareRegistrationDates","alwaysOnline","larpOfficialBadge"):
    check("settings."+key+" = false" in read("submodules/TelegramUIPreferences/Sources/AlkuGramSettings.swift"),key)
t="submodules/TelegramUI/Sources/"; u="submodules/TelegramUIPreferences/Sources/"
rules=[(t+"AlkuGramServiceRequest.swift","shopRequest","return .fail"),(t+"AlkuGramStats.swift","setup",None),(t+"AlkuGramCrashReporter.swift","uploadPendingReport",None),(t+"AlkuGramUpdateChecker.swift","check",None),(t+"AlkuGramPlugins.swift","install","return nil"),(t+"AlkuGramPlugins.swift","installedPlugins","return []"),(t+"AlkuGramRegistrationCollector.swift","flush",None),(u+"AlkuGramWebPush.swift","subscription","return nil"),(u+"AlkuGramWebPush.swift","setRelayEndpointRevoked","return .complete()"),(u+"AlkuGramPresence.swift","refreshIfNeeded",None),(u+"AlkuGramHidden.swift","signedInitData","return .single(nil)"),("submodules/TelegramUI/Components/Gifts/GiftViewScreen/Sources/AlkuGramGiftMarket.swift","info","return .single(nil)")]
for file,name,result in rules:
    body=function(file,name)
    check(all(x not in body for x in ["URLSession","URLRequest","dataTask","shopRequest(",".start(","FileManager"]),name+": no external access")
    if result: check(result in body,name+": neutral result")
check("https://t.me/Alkugram" not in read(t+"TelegramRootController.swift"),"no first-run channel")
# Check the actual packaged alternative list and the hand-maintained fallback agree.
alt = {slot for slot, kind in rows if kind != "default"}
folders = set(re.findall(r'"([^"]+)"', re.search(r'alternate_icon_folders = \[(.*?)\]', build, re.S).group(1)))
check(folders == alt,"exactly 7 Bazel alternatives")
fallback = plistlib.loads((root/"Telegram/Telegram-iOS/Info.plist").read_bytes())
for device in ["CFBundleIcons", "CFBundleIcons~ipad"]:
    entries=fallback[device]["CFBundleAlternateIcons"]
    check(set(entries)==alt, device+": exact 7 IDs")
    for slot,entry in entries.items():
        for base in entry["CFBundleIconFiles"]:
            check(any((root/f"Telegram/Telegram-iOS/{slot}.alticon").glob(base+"*.png")),device+": "+base)
check("requestSetAlternateIconName(icon.isDefault ? nil : icon.name" in read("submodules/SettingsUI/Sources/Themes/ThemeSettingsController.swift"),"system nil resets primary icon")
# User-visible names must agree with Android's release 73205, not legacy artwork slugs.
picker=read("submodules/SettingsUI/Sources/Themes/ThemeSettingsAppIconItem.swift")
check('case "Zetgram": name = russian ? "Океан" : "Ocean"' in picker, "localized icon name")
check('case "New2": name = russian ? "Ирис" : "Iris"' in picker, "localized icon name")
check('case "New1": name = russian ? "Хвоя" : "Pine"' in picker, "localized icon name")
check('case "BlackIcon": name = russian ? "Вишня" : "Cherry"' in picker, "localized icon name")
check('case "BlueClassicIcon": name = russian ? "Небо" : "Sky"' in picker, "localized icon name")
check('case "BlackClassicIcon": name = russian ? "Сирень" : "Lilac"' in picker, "localized icon name")
check('case "BlueFilledIcon": name = russian ? "Мята" : "Mint"' in picker, "localized icon name")
check('case "BlackFilledIcon": name = russian ? "Роза" : "Rose"' in picker, "localized icon name")
print(f"PASS: {len(icons)} opaque complete PNGs; 8 picker variants; 4 plists; localization, identity, restricted feature flags and {len(rules)} isolated service paths.")
