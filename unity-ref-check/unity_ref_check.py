# SPDX-License-Identifier: MIT
"""Find broken asset references in a Unity project without opening the editor. Read-only.

  python unity_ref_check.py branch [--assets DIR] REPO BASE BRANCH [BRANCH ...]
      For every prefab a git branch adds or changes: does anything still point at an
      object (fileID) that no longer exists inside that prefab? No checkout needed.

  python unity_ref_check.py scan [--packages DIR]... [--out FILE] PROJECT
      The whole Assets folder on disk: missing guids, duplicate guids, assets without
      a .meta, .meta files without an asset.

  python unity_ref_check.py deps [--packages DIR]... PROJECT OTHER_PROJECT ASSET [ASSET ...]
      Everything an asset pulls in, and which of those files OTHER_PROJECT already has.

--assets    folder to look in, relative to the repository root (default: Assets)
--packages  folder with package sources, so guids that live in packages are not reported
            as missing. Repeat it: usually <project>/Library/PackageCache and
            <editor>/Data/Resources/PackageManager/BuiltInPackages
"""
import argparse
import collections
import os
import re
import subprocess
import sys

GUID = re.compile(rb"guid: ([0-9a-f]{32})")
META = re.compile(rb"^guid: ([0-9a-f]{32})", re.M)
TEXT = {".prefab", ".mat", ".controller", ".overridecontroller", ".asset", ".anim", ".unity", ".mask", ".playable",
        ".shadergraph", ".shadersubgraph", ".vfx", ".rendertexture", ".asmdef", ".asmref", ".inputactions"}


# ---- branch: fileIDs, read straight from git objects ----

def git(repo, *args):
    r = subprocess.run(["git", "-C", repo, "-c", "core.quotepath=false", *args], capture_output=True)
    return r.stdout.decode("utf-8", "replace")


def branch(repo, base, branches, assets):
    for b in branches:
        mb = git(repo, "merge-base", base, b).strip()
        if not mb:
            sys.exit(f"git found no common ancestor of {base} and {b} in {repo} (check the path and the names)")
        if not git(repo, "ls-tree", b, "--", assets):
            sys.exit(f"folder not found in {b}: {assets}")
        files = [f for f in git(repo, "diff", "--name-only", "--diff-filter=AMR", mb, b, "--", assets).splitlines() if f.endswith(".prefab")]
        checked = bad = maybe = 0
        for f in files:
            m = re.search(r"guid: (\w+)", git(repo, "show", f"{b}:{f}.meta"))
            if not m:
                print(f"[{b}] no .meta: {f}")
                continue
            guid = m.group(1)
            text = git(repo, "show", f"{b}:{f}")
            ids = set(re.findall(r"^--- !u!\d+ &(-?\d+)", text, re.M))
            # A prefab that contains other prefabs does not list their inner objects, so an unknown id may still be valid.
            nested = re.search(r"^--- !u!1001 &", text, re.M)
            hits = git(repo, "grep", "-n", guid, b, "--", *(f"{assets}/*{e}" for e in (".prefab", ".asset", ".unity", ".mat", ".controller")))
            for line in hits.splitlines():
                for fid in re.findall(r"fileID: (-?\d+), guid: " + guid, line):
                    checked += 1
                    if fid not in ids and fid != "100100000":  # 100100000 is the prefab asset itself
                        if nested:
                            maybe += 1
                        else:
                            bad += 1
                        print(f"[{b}] {'MAYBE (nested prefab)' if nested else 'BROKEN'} {line.split(':', 1)[1][:150]}  ->  {f}")
        print(f"[{b}] changed prefabs: {len(files)}, references checked: {checked}, broken: {bad}, maybe (nested prefab): {maybe}")


# ---- scan / deps: guids, read from files on disk ----

def metas(root):
    if not os.path.isdir(root):
        sys.exit(f"folder not found: {root}")
    at = collections.defaultdict(list)
    for d, dirs, files in os.walk(root):
        for f in files:
            if f.endswith(".meta"):
                p = os.path.join(d, f)
                with open(p, "rb") as h:
                    m = META.search(h.read(4096))
                if m:
                    at[m.group(1).decode()].append(p[:-5])
    return at


def refs(path):
    out = set()
    for p in (path, path + ".meta"):
        if not os.path.isfile(p) or (p == path and os.path.splitext(path)[1].lower() not in TEXT):
            continue
        with open(p, "rb") as h:
            data = h.read()
        own = META.search(data) if p.endswith(".meta") else None
        out |= {g.decode() for g in GUID.findall(data)} - ({own.group(1).decode()} if own else set())
    return {g for g in out if not g.startswith("0000000000000000")}  # engine built-ins


def packs(folders):
    at = {}
    for r in folders:
        at.update(metas(r))
    return at


def deps(src, other, roots, packages):
    mine, theirs, pack = metas(os.path.join(src, "Assets")), metas(os.path.join(other, "Assets")), packs(packages)
    for root in roots:
        seen, todo, bad = {}, [os.path.join(src, root)], []
        while todo:
            p = os.path.normpath(todo.pop())
            if p in seen:
                continue
            seen[p] = os.path.getsize(p)
            for g in refs(p):
                if g in mine:
                    todo.append(mine[g][0])
                elif g not in pack:
                    bad.append((g, p))
        print(f"\n## {root}\n{len(seen)} files, {sum(seen.values()) / 1e6:.2f} MB, missing references: {len(bad)}")
        for p in sorted(seen):
            with open(p + ".meta", "rb") as h:
                g = META.search(h.read()).group(1).decode()
            has = "already in the other project: " + os.path.relpath(theirs[g][0], other) if g in theirs else ""
            print(f"  {seen[p]:>9} {os.path.relpath(p, src)}  {has}")
        for g, p in bad:
            print("  missing", g, os.path.relpath(p, src))


def scan(root, packages, out=None):
    assets = os.path.join(root, "Assets")
    at, pack = metas(assets), packs(packages)
    lines = []
    dup = {g: p for g, p in at.items() if len(p) > 1}
    clash = {g: p for g, p in at.items() if g in pack}
    bare, orphan, broken = [], [], []
    for d, dirs, files in os.walk(assets):
        for f in files + dirs:
            p = os.path.join(d, f)
            if f.endswith(".meta"):
                if not os.path.exists(p[:-5]):
                    orphan.append(p)
                continue
            if not os.path.exists(p + ".meta"):
                bare.append(p)
        for f in files:
            if f.endswith(".meta"):
                continue
            p = os.path.join(d, f)
            for g in refs(p):
                if g not in at and g not in pack:
                    broken.append((p, g))
    rel = lambda p: os.path.relpath(p, root)
    lines.append(f"duplicate guids: {len(dup)}, guids also used by a package: {len(clash)}, missing references: {len(broken)}, without .meta: "
                 f"{sum(os.path.isfile(p) for p in bare)} files and {sum(os.path.isdir(p) for p in bare)} folders, leftover .meta: {len(orphan)}")
    for g, p in dup.items():
        lines.append("duplicate " + g + " " + ", ".join(map(rel, p)))
    for g, p in clash.items():
        lines.append("also in a package " + g + " " + rel(p[0]))
    for p, g in sorted(broken):
        lines.append(f"missing {g} {rel(p)}")
    for p in orphan:
        lines.append("leftover " + rel(p))
    for p in sorted(bare):
        lines.append("no .meta " + rel(p))
    if out:
        with open(out, "w", encoding="utf-8") as h:
            h.write("\n".join(lines) + "\n")
    n = len(dup) + len(clash) + len(broken) + len(orphan)
    print("\n".join(lines[:1 + min(n, 80)]))  # the console gets the first 80; --out gets everything


def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("branch")
    p.add_argument("--assets", default="Assets")
    p.add_argument("repo")
    p.add_argument("base")
    p.add_argument("branches", nargs="+")
    p = sub.add_parser("scan")
    p.add_argument("--packages", action="append", default=[])
    p.add_argument("--out")
    p.add_argument("project")
    p = sub.add_parser("deps")
    p.add_argument("--packages", action="append", default=[])
    p.add_argument("project")
    p.add_argument("other")
    p.add_argument("roots", nargs="+")
    a = ap.parse_args()
    if a.cmd == "branch":
        branch(a.repo, a.base, a.branches, a.assets.rstrip("/\\"))
    elif a.cmd == "scan":
        scan(a.project, a.packages, a.out)
    else:
        deps(a.project, a.other, a.roots, a.packages)


if __name__ == "__main__":
    main()
