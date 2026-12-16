#!/usr/bin/env python3
"""Patch decoded Apktool files without assuming stable obfuscated class names."""
import argparse
import pathlib
import re
import shutil
import xml.etree.ElementTree as ET

OLD_URL = "https://res.viayoo.com/v1/latest_cn.json"
NEW_URL = "https://raw.githubusercontent.com/Scluzlep/via-safari/main/latest_cn.json"
RELEASE_URL = "https://github.com/Scluzlep/via-safari/releases/latest"
ANDROID_NS = "http://schemas.android.com/apk/res/android"
A = lambda name: f"{{{ANDROID_NS}}}{name}"

def report_update_candidates(base):
    """Log targeted hints from public APK code/resources, without guessing a patch."""
    pattern = re.compile(r"viayoo\.com|latest_cn|latest_[a-z]+\.json", re.I)
    shown = 0
    for file in sorted(base.rglob("*")):
        if file.suffix not in (".smali", ".xml", ".json", ".txt", ".html", ".js") or not file.is_file():
            continue
        try:
            for number, line in enumerate(file.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
                match = pattern.search(line)
                if match:
                    snippet = line[max(0, match.start() - 80):match.end() + 120].strip()
                    print(f"Update candidate {file.relative_to(base)}:{number}: {snippet}", flush=True)
                    shown += 1
                    if shown >= 60:
                        print("Update candidate output capped at 60 matches", flush=True)
                        return
        except OSError as exc:
            print(f"Unable to inspect {file.relative_to(base)}: {exc}", flush=True)
    print(f"Update candidate matches: {shown}", flush=True)


METHOD = re.compile(r"(?ms)^\.method[ \t]+[^\n]+\n.*?^\.end method[ \t]*$")
CONTEXT_STRING = r"\(Landroid/content/Context;Ljava/lang/String;\)V"
TARGET = r"L[^;\s]+;->[^\s(]+" + CONTEXT_STRING


def patch_market_update(sources):
    """Redirect the About page's verified market-update action, not other market links."""
    market = set()
    for _, content in sources:
        for method in METHOD.finditer(content):
            body = method.group()
            if ('"market://details?id="' not in body or
                    '"https://sj.qq.com/appdetail/"' not in body or
                    '"android.intent.action.VIEW"' not in body):
                continue
            cls = re.search(r"(?m)^\.class[^\n]*\s(L[^;\s]+;)[ \t]*$", content)
            declaration = re.search(r"(?m)^\.method[ \t]+[^\n]*\bstatic\b[^\n]*?[ \t]([^\s(]+" + CONTEXT_STRING + r")$", body)
            if cls and declaration:
                market.add(cls.group(1) + "->" + declaration.group(1))
    if len(market) != 1:
        raise ValueError(f"Expected one verified market-opening method; found {len(market)}")
    market_target = next(iter(market))
    candidates = []
    call = re.compile(
        r'(?m)^(?P<indent>[ \t]*)const-string(?:/jumbo)?[ \t]+(?P<pkg>[vp]\d+),[ \t]*"mark\.via"[ \t]*\n'
        r'(?P<gap>(?:[ \t]*(?:#[^\n]*|\.line[ \t]+\d+)?\n)*)'
        r'(?P<invoke>[ \t]*invoke-static[ \t]+\{[ \t]*(?P<context>[vp]\d+),[ \t]*(?P=pkg)[ \t]*\},[ \t]*)'
        + re.escape(market_target) + r'[ \t]*$'
    )
    for file, content in sources:
        methods = list(METHOD.finditer(content))
        for method in methods:
            body = method.group()
            if ('"https://beian.miit.gov.cn/"' not in body or
                    '"https://github.com/tuyafeng/Via"' not in body):
                continue
            matches = list(call.finditer(body))
            if len(matches) != 1:
                continue
            openers = set()
            for sibling in methods:
                code = sibling.group()
                if 'Landroid/text/TextUtils;->isEmpty(Ljava/lang/CharSequence;)Z' not in code:
                    continue
                if 'Landroidx/fragment/app/Fragment;->' not in code:
                    continue
                for target in re.findall(r'(?m)^[ \t]*invoke-static[ \t]+\{[^}\n]+\},[ \t]*(' + TARGET + r')[ \t]*$', code):
                    if target != market_target:
                        openers.add(target)
            if len(openers) != 1:
                raise ValueError(f"Expected one About URL opener in {file}; found {len(openers)}")
            match = matches[0]
            replacement = (f'{match["indent"]}const-string {match["pkg"]}, "{RELEASE_URL}"\n'
                           + match["gap"] + match["invoke"] + next(iter(openers)))
            start, end = method.start() + match.start(), method.start() + match.end()
            candidates.append((file, content[:start] + replacement + content[end:]))
    if len(candidates) != 1:
        raise ValueError(f"Expected one About market-update action; found {len(candidates)}")
    file, content = candidates[0]
    file.write_text(content, encoding="utf-8")
    print(f"About update action redirected to Release page: {file}", flush=True)
    return "release-page"


def patch_update(base):
    sources = [(file, file.read_text(encoding="utf-8")) for file in sorted(base.rglob("*.smali"))]
    hits = [(file, text) for file, text in sources if OLD_URL in text]
    count = sum(text.count(OLD_URL) for _, text in hits)
    if count == 1:
        file, text = hits[0]
        file.write_text(text.replace(OLD_URL, NEW_URL), encoding="utf-8")
        return "native-feed"
    if count != 0:
        raise ValueError(f"Ambiguous native update URL: {count} matches")
    try:
        return patch_market_update(sources)
    except ValueError:
        report_update_candidates(base)
        raise


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--decoded", type=pathlib.Path, required=True)
    parser.add_argument("--version", type=int, required=True)
    parser.add_argument("--mode-file", type=pathlib.Path)
    args = parser.parse_args()
    base = args.decoded
    if not (1 <= args.version < 2147483648):
        raise ValueError("Invalid versionCode")
    manifest = base / "AndroidManifest.xml"
    ET.register_namespace("android", ANDROID_NS)
    tree = ET.parse(manifest)
    root = tree.getroot()
    if root.get("package") != "mark.via":
        raise ValueError(f"Incorrect package: {root.get('package')}")
    root.set(A("versionCode"), str(args.version))
    app = root.find("application")
    if app is None:
        raise ValueError("Missing application entry")
    app.set(A("label"), "Safari")
    app.set(A("icon"), "@drawable/safari_launcher")
    app.set(A("roundIcon"), "@drawable/safari_launcher")

    launchers = 0
    for entry in app:
        if entry.tag not in ("activity", "activity-alias"):
            continue
        for intent in entry.findall("intent-filter"):
            has_main = any(x.get(A("name")) == "android.intent.action.MAIN" for x in intent.findall("action"))
            has_launcher = any(x.get(A("name")) == "android.intent.category.LAUNCHER" for x in intent.findall("category"))
            if has_main and has_launcher:
                entry.set(A("label"), "Safari")
                entry.set(A("icon"), "@drawable/safari_launcher")
                entry.set(A("roundIcon"), "@drawable/safari_launcher")
                launchers += 1
    if launchers < 1:
        raise ValueError("No launcher entry found; refuse to publish")
    tree.write(manifest, encoding="utf-8", xml_declaration=True)

    source = pathlib.Path("assets/safari26.png")
    if source.read_bytes()[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError("Source icon is not PNG")
    target_dir = base / "res" / "drawable-nodpi"
    target_dir.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(source, target_dir / "safari_launcher.png")

    yaml = base / "apktool.yml"
    y = yaml.read_text(encoding="utf-8")
    y, num = re.subn(r"(?m)^(\s*versionCode:)\s*.*$", lambda m: m.group(1) + f" {args.version}", y)
    if num != 1:
        raise ValueError("apktool.yml versionCode not found or ambiguous")
    yaml.write_text(y, encoding="utf-8")

    mode = patch_update(base)
    if args.mode_file:
        args.mode_file.write_text(mode + "\n", encoding="utf-8")
    print(f"Launcher entries: {launchers}; update mode: {mode}; versionCode={args.version}")

if __name__ == "__main__":
    main()
