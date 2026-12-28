#!/usr/bin/env python3
"""Review draft for native iOS CI, without a developer account or publication."""
import argparse, hashlib, json, os, pathlib, platform, plistlib, re, shutil, subprocess, sys, tempfile, zipfile
from types import SimpleNamespace
P = pathlib.Path
HASH = "dd466352a3e4d3581b8898740ee1ff208866ccbe25f8d367c5dcb950219587e6"
BUNDLE = "org.zetgram.ios.preview"
def run(*args):
    return subprocess.check_output(args, text=True).strip()
def need(ok, reason):
    if not ok:
        raise SystemExit(reason)
def check_ipa(ipa):
    need(ipa.is_file(), "No real device IPA produced")
    with zipfile.ZipFile(ipa) as z:
        names = z.namelist()
        need(z.testzip() is None, "Invalid ZIP")
        for name in names:
            p = pathlib.PurePosixPath(name)
            need(not p.is_absolute() and ".." not in p.parts, "Invalid ZIP member")
        pl = [n for n in names if re.fullmatch(r"Payload/[^/]+\.app/Info\.plist", n)]
        need(len(pl)==1, "Missing main app plist")
        d = plistlib.loads(z.read(pl[0]))
        need(d.get("CFBundleIdentifier")==BUNDLE and d.get("CFBundleDisplayName")=="Zetgram", "Wrong app")
        need("iPhoneOS" in d.get("CFBundleSupportedPlatforms",[]), "Simulator is not a device archive")
        need(not any(".appex/" in n or "embedded.mobileprovision" in n for n in names), "Unexpected extension/profile")
        name = d.get("CFBundleExecutable","")
        need(re.fullmatch(r"[\w.-]+",name) is not None, "Bad executable name")
        with tempfile.TemporaryDirectory() as tmp:
            exe = P(tmp)/"executable"
            exe.write_bytes(z.read(pl[0].rsplit("/",1)[0]+"/"+name))
            need(run("xcrun","lipo","-archs",str(exe))=="arm64", "Not device ARM64")
            need(re.search(r"\bplatform\s+IOS\b",run("xcrun","vtool","-show-build","-arch","arm64",str(exe)),re.I) is not None,
                 "Not iOS device Mach-O")
            signing=subprocess.run(["codesign","-d","--verbose=4",str(exe)],text=True,capture_output=True)
            evidence=signing.stdout+signing.stderr
            need(not re.search(r"(?m)^Authority=.+",evidence),"Unexpected issued signing identity")
            print("Signing inspection: ad-hoc-only or unsigned, no provisioned profile")
    with ipa.open("rb") as f:
        print("COMPILED DEVICE IPA:",ipa.name,ipa.stat().st_size,hashlib.file_digest(f,"sha256").hexdigest())
    print("Not Apple-provisioned. No iPhone launch/login confirmed. Do not install without owner/device signing.")
def main():
    p=argparse.ArgumentParser()
    p.add_argument("--stage",choices=("preflight","analyze","simulator","device"),default="preflight")
    a=p.parse_args()
    root=P.cwd()
    need((root/"Telegram/BUILD").is_file(),"Run only from reviewed Zetgram checkout")
    need(not run("git","status","--porcelain","--untracked-files=no"),"Dirty tracked source")

    v=json.loads((root/"versions.json").read_bytes())
    need(v=={"app":"13.5","xcode":"27.1","deploy_xcode":"27.1","bazel":"9.2.0:"+HASH,"macos":"27"},"Toolchain changed")
    lfs=run("git","lfs","ls-files","--name-only").splitlines()
    need(not lfs, "Publication source must have no LFS pointers")
    # Verify pinned manifest against all committed paths prior to importing build scripts.
    subprocess.run([sys.executable,"tools/zetgram/check_public_source.py"],check=True)
    subprocess.run([sys.executable,"tools/zetgram/check_ios_brand.py"],check=True)
    subprocess.run([sys.executable,"tools/zetgram/check_app_group_isolation.py"],check=True)
    subprocess.run([sys.executable,"tools/zetgram/check_release_privacy.py"],check=True)
    need(platform.system()=="Darwin" and platform.machine()=="arm64","Apple Silicon macOS required")
    need(run("sw_vers","-productVersion").split(".")[0]=="27","macOS 27 needed")
    need(run("xcodebuild","-version").splitlines()[0]=="Xcode 27.1","Select exact Xcode 27.1")
    need(run("xcrun","--sdk","iphoneos","--show-sdk-version")=="27.1","Wrong iOS SDK")
    free=shutil.disk_usage(root).free/2**30
    ram=int(run("sysctl","-n","hw.memsize"))/2**30
    print(f"Actual runner: {free:.1f} GiB disk free; {ram:.1f} GiB RAM; {os.cpu_count()} cores")
    with tempfile.TemporaryDirectory(prefix="zetgram-policy-test-") as testdir:
        test=pathlib.Path(testdir)/"appgroup-policy"
        subprocess.run(["xcrun","swiftc","submodules/TelegramUIPreferences/Sources/AlkuGramAppGroup.swift",
                        "tools/zetgram/appgroup_policy_test.swift","-o",str(test)],check=True)
        subprocess.run([str(test)],check=True)
    if a.stage=="preflight":return
    # Safety stop gates, estimates rather than observed required resources.
    minimum=10 if a.stage=="analyze" else 35
    need(free>=minimum,f"Estimated lower gate: {minimum} GiB free; stop, do not delete runner files")
    need(ram>=7,"RAM below minimum trial gate")
    cfg=json.loads((root/"build-system/zetgram-development.example.json").read_bytes())
    cfg.update(api_id="0",api_hash="0"*32,team_id="ZZZZZZZZZZ",is_internal_build="false",is_appstore_build="false",enable_siri=False,enable_icloud=False)
    print("Synthetic API fields for compiler only. Do not attempt Telegram login.")
    sys.path.insert(0,str(root/"build-system/Make"))
    import Make
    need(Make.PostboxImportCheck.run(str(root))==0,"Postbox import check failed")
    need(Make.QuickJSImportCheck.run(str(root))==0,"QuickJS import check failed")
    bazel=Make.locate_bazel(str(root),None,None)
    with open(bazel,"rb") as f:need(hashlib.file_digest(f,"sha256").hexdigest()==HASH,"Bazel digest mismatch")
    cmd=Make.BazelCommandLine(bazel,False,False,None)
    startup=cmd.get_startup_bazel_arguments
    cmd.get_startup_bazel_arguments=lambda: startup()+["--nosystem_rc","--nohome_rc"]
    cmd.set_lock(True)
    cmd.set_enable_sandbox(True)
    cmd.set_disable_provisioning_profiles()
    cmd.set_disable_extensions()
    cmd.set_custom_target("//Telegram:Telegram")
    cmd.set_configuration("debug_arm64" if a.stage=="device" else "debug_sim_arm64")
    cmd.set_build_number("100001")
    cmd.common_build_args+=["--jobs=2","--local_resources=cpu=2","--local_resources=memory=4096","--features=disable_legacy_signing"]
    if a.stage=="analyze":cmd.common_build_args+=["--nobuild"]
    if a.stage=="simulator":cmd.common_build_args+=["--features=apple.skip_codesign_simulator_bundles"]
    with tempfile.TemporaryDirectory(prefix="zetgram-config-") as tmp:
        path=P(tmp)/"compile.json";path.write_text(json.dumps(cfg))
        opts=SimpleNamespace(configurationPath=str(path),gitCodesigningRepository=None,codesigningInformationPath=None,xcodeManagedCodesigning=True)
        Make.resolve_configuration(str(root),cmd,opts,None)
        cmd.invoke_build()
    if a.stage=="device":
        ipa=root/"bazel-bin/Telegram/Telegram.ipa"
        check_ipa(ipa)
        output=root/"build-output"/"compile-only"
        output.mkdir(parents=True,exist_ok=True)
        name=output/"Zetgram-DEVICE-COMPILE-ONLY-NOT-SIGNED-NO-LOGIN.ipa"
        shutil.copyfile(ipa,name)
        with name.open("rb") as f: digest=hashlib.file_digest(f,"sha256").hexdigest()
        (output/"SHA256.txt").write_text(digest+"  "+name.name+"\n")
        (output/"NOT_INSTALLABLE.txt").write_text("Synthetic Telegram API config, no valid Apple signature, not suitable for sign-in or direct installation. Native ARM64 compilation only.\n")
    elif a.stage=="simulator":print("Simulator compilation only; no launch or device acceptance.")
if __name__=="__main__":main()
