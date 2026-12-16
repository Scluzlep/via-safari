#!/usr/bin/env python3
"""Experimental, version-pinned port of the real 20261210 updater methods."""
import argparse
import pathlib
import re

PREFIX = "Lmark/via/safari/legacy/"
CORE, CONFIG, CLICK, BRIDGE = (PREFIX + name + ";" for name in ("Core", "Config", "Click", "Bridge"))
DIALOG = "Lcom/tuyafeng/support/dialog/a;"
DIALOG_J = "Lcom/tuyafeng/support/dialog/a$j;"
DIALOG_M = "Lcom/tuyafeng/support/dialog/a$m;"
OLD_RELEASE = "https://github.com/Scluzlep/via-safari/releases/latest"
FEED = "https://raw.githubusercontent.com/Scluzlep/via-safari/main/latest_cn.json"
METHOD = re.compile(r"(?ms)^\.method[ \t]+[^\n]+\n.*?^\.end method[ \t]*$")


def once(text, old, new):
    if text.count(old) != 1:
        raise ValueError(f"Expected exactly one occurrence of {old!r}")
    return text.replace(old, new, 1)


def sub_once(pattern, replacement, text):
    text, count = re.subn(pattern, replacement, text)
    if count != 1:
        raise ValueError(f"Expected exactly one match of {pattern!r}; found {count}")
    return text


def source(root, name):
    matches = list(root.glob(f"smali*/{name}.smali"))
    if len(matches) != 1:
        raise ValueError(f"Expected one old class {name}; found {matches}")
    return matches[0].read_text(encoding="utf-8")


def extract(text, signature):
    matches = [m.group() for m in METHOD.finditer(text)
               if m.group().splitlines()[0].split()[-1] == signature]
    if len(matches) != 1:
        raise ValueError(f"Expected exactly one old method {signature}")
    lines = matches[0].splitlines()
    flags = [x for x in lines[0].split()[1:-1]
             if x not in ("private", "protected", "public")]
    lines[0] = ".method public " + " ".join(flags + [signature])
    return "\n".join(lines) + "\n"


def rename(text):
    for old, new in (("Lxo3$a;", CONFIG), ("Lxo3;", CORE), ("Lqo3;", CLICK)):
        text = text.replace(old, new)
    return text


def constant_string(text, field, method):
    return sub_once(
        rf"(?m)^([ \t]*)sget ([vp]\d+), {re.escape(field)}[ \t]*$",
        lambda m: f"{m[1]}invoke-static {{}}, {BRIDGE}->{method}()Ljava/lang/String;\n"
                  f"{m[1]}move-result-object {m[2]}", text)


def port(old, new, version):
    if version != 20261214:
        raise ValueError("Experimental port is validated only against the supplied 20261214 structure")
    old_core = source(old, "xo3")
    old_config = source(old, "xo3$a")
    old_click = source(old, "qo3")
    fetch = extract(old_core, "k()Lxo3$a;")
    fetch = once(fetch, "Ltz;->h()Z", CORE + "->isPlay()Z")
    fetch = once(fetch, "Lyk3;->e(Ljava/lang/Throwable;)V", CORE + "->log(Ljava/lang/Throwable;)V")
    fetch = sub_once(
        r"(?m)^([ \t]*)check-cast (v3), Ljava/net/HttpURLConnection;[ \t]*$",
        lambda m: m[0] + "\n" + m[1] + "const/16 v4, 0x3a98\n"
        + m[1] + "invoke-virtual {v3, v4}, Ljava/net/URLConnection;->setConnectTimeout(I)V\n"
        + m[1] + "invoke-virtual {v3, v4}, Ljava/net/URLConnection;->setReadTimeout(I)V",
        fetch)
    if FEED not in fetch:
        raise ValueError("Old updater does not contain the expected project feed")
    config_methods = []
    for sig in ("<init>()V", "d()Ljava/lang/String;", "e()Ljava/lang/String;",
                "f()Ljava/lang/String;", "g()J", "h()I", "i()Z",
                "l(Ljava/lang/String;)V"):
        method = extract(old_config, sig)
        if sig == "i()Z":
            method = once(method, "0x135295a", hex(version))
        config_methods.append(method)
    config = (f".class public final {CONFIG}\n.super Ljava/lang/Object;\n\n"
              ".field private a:J\n.field private b:I\n"
              ".field private c:Ljava/lang/String;\n.field private d:Ljava/lang/String;\n"
              ".field private e:Ljava/lang/String;\n\n" + "\n".join(config_methods))
    md5 = extract(old_core, "m(Landroid/content/Context;Landroid/net/Uri;)Ljava/lang/String;")
    md5 = once(md5, "Lyk3;->j(Ljava/lang/Throwable;)V", CORE + "->log(Ljava/lang/Throwable;)V")
    dialog = extract(old_core, "h(Landroid/app/Activity;Lxo3$a;)V")
    dialog = constant_string(dialog, "Loh2;->b9:I", "title")
    dialog = constant_string(dialog, "Loh2;->C:I", "downloadLabel")
    for field in ("Loh2;->O7:I", "Lxg2;->q1:I"):
        dialog = sub_once(rf"(?m)^([ \t]*)sget ([vp]\d+), {re.escape(field)}[ \t]*$",
                          lambda m: f"{m[1]}const/4 {m[2]}, 0x0", dialog)
    for old_sig, new_sig in (
        ("l(Landroid/content/Context;)", "k(Landroid/content/Context;)"),
        ("e0(I)", "d0(Ljava/lang/String;)"),
        ("K(Ljava/lang/CharSequence;)", "I(Ljava/lang/CharSequence;)"),
        ("u(Z)", "t(Z)"),
        (f"X(I{DIALOG_J})", f"W(Ljava/lang/String;{DIALOG_J})"),
        ("P(ILandroid/view/View$OnClickListener;)", "N(ILandroid/view/View$OnClickListener;)"),
        ("g0()", "e0()"),
    ):
        dialog = once(dialog, DIALOG + "->" + old_sig + DIALOG if old_sig != "g0()" else DIALOG + "->g0()V",
                      DIALOG + "->" + new_sig + DIALOG if old_sig != "g0()" else DIALOG + "->e0()V")
    dialog = once(dialog, "Llg2;->q(Landroid/content/Context;II)V",
                  BRIDGE + "->noUpdate(Landroid/content/Context;II)V")
    callback = (f".class public final {CLICK}\n.super Ljava/lang/Object;\n"
                f".implements {DIALOG_J}\n\n.field private final a:Landroid/app/Activity;\n"
                f".field private final b:{CONFIG}\n\n"
                + extract(old_click, "<init>(Landroid/app/Activity;Lxo3$a;)V")
                + extract(old_click, f"a(Landroid/view/View;{DIALOG_M})V"))
    core = (f".class public final {CORE}\n.super Ljava/lang/Object;\n\n"
            + fetch + "\n" + extract(old_core, "i([B)Ljava/lang/String;") + "\n"
            + md5 + "\n" + extract(old_core, "x(Landroid/content/Context;Landroid/net/Uri;Ljava/lang/String;)Z")
            + "\n" + dialog + "\n"
            + extract(old_core, f"a(Landroid/net/Uri;Landroid/app/Activity;Landroid/view/View;{DIALOG_M})V")
            + f"""
.method public static isPlay()Z
    .locals 1
    const/4 v0, 0x0
    return v0
.end method

.method public static log(Ljava/lang/Throwable;)V
    .locals 0
    invoke-virtual {{p0}}, Ljava/lang/Throwable;->printStackTrace()V
    return-void
.end method

.method public static e(Landroid/app/Activity;{CONFIG}Landroid/view/View;{DIALOG_M})V
    .locals 0
    invoke-static {{p0, p1}}, {BRIDGE}->download(Landroid/app/Activity;{CONFIG})V
    return-void
.end method

.method public static install(Landroid/app/Activity;Landroid/net/Uri;)V
    .locals 1
    const/4 v0, 0x0
    invoke-static {{p1, p0, v0, v0}}, {CORE}->a(Landroid/net/Uri;Landroid/app/Activity;Landroid/view/View;{DIALOG_M})V
    return-void
.end method
""")
    destination = new / "smali" / "mark" / "via" / "safari" / "legacy"
    if destination.exists():
        raise ValueError("Legacy namespace already exists")
    # The normal branding patch has located the exact About update action.
    candidates = []
    for file in new.glob("smali*/**/*.smali"):
        text = file.read_text(encoding="utf-8")
        if OLD_RELEASE in text:
            candidates.append((file, text))
    if len(candidates) != 1:
        raise ValueError(f"Expected one About release redirect, found {len(candidates)}")
    file, text = candidates[0]
    pattern = (r'(?m)^([ \t]*const-string(?:/jumbo)?[ \t]+([vp]\d+),[ \t]*")'
               + re.escape(OLD_RELEASE) + r'("[ \t]*\n(?:[ \t]*(?:#[^\n]*|\.line[ \t]+\d+)?\n)*)'
               + r'([ \t]*invoke-static[ \t]+\{[ \t]*[vp]\d+,[ \t]*\2[ \t]*\},[ \t]*)'
               + r'L[^;\s]+;->[^\s(]+\(Landroid/content/Context;Ljava/lang/String;\)V[ \t]*$')
    text = sub_once(pattern, lambda m: m[1] + FEED + m[3] + m[4]
                    + BRIDGE + "->check(Landroid/content/Context;Ljava/lang/String;)V", text)
    destination.mkdir(parents=True)
    for name, content in (("Core", core), ("Config", config), ("Click", callback)):
        content = rename(content)
        if re.search(r"L(?:xo3(?:\$a)?|qo3|tz|yk3|oh2|xg2|lg2);", content):
            raise ValueError(f"Unmapped old dependency in {name}")
        (destination / (name + ".smali")).write_text(content, encoding="utf-8")
    file.write_text(text, encoding="utf-8")
    print("Ported original JSON fetch, parser, version check, dialog, MD5 and install action")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--old", type=pathlib.Path, required=True)
    parser.add_argument("--new", type=pathlib.Path, required=True)
    parser.add_argument("--version", type=int, required=True)
    args = parser.parse_args()
    port(args.old, args.new, args.version)
