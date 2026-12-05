# -*- coding: utf-8 -*-
"""Second pass: for every unresolved quoted path, look for the same basename anywhere in the vehicle."""
import os
import re
import sys
from collections import defaultdict
OMSI_ROOT = os.environ.get("OMSI_ROOT") or os.getcwd()

VEH = sys.argv[1] if len(sys.argv) > 1 else os.path.join(OMSI_ROOT, "Vehicles", "SKM6126 series")
OMSI = sys.argv[2] if len(sys.argv) > 2 else OMSI_ROOT
EXT = re.compile(r"\.(o3d|dds|bmp|png|jpg|tga|wav|ogg|mp3|osc|cfg|sco|hof|txt|bus|org|cti|ini)$", re.I)
QUOTED = re.compile(r'"([^"\r\n]{2,180})"')
TEXT_EXT = (".cfg", ".osc", ".bus", ".sco", ".cti", ".txt", ".hof", ".org")


def build_index(root):
    idx = defaultdict(list)
    for dirpath, _, files in os.walk(root):
        for n in files:
            idx[n.lower()].append(os.path.join(dirpath, n))
    return idx


def ci(paths):
    return any(os.path.exists(p) for p in paths)


def main():
    idx = build_index(OMSI)
    real_missing = defaultdict(set)
    fixed = 0
    for dirpath, _, files in os.walk(VEH):
        for name in files:
            if not name.lower().endswith(TEXT_EXT):
                continue
            p = os.path.join(dirpath, name)
            raw = open(p, "rb").read()
            for enc in ("utf-8-sig", "gbk", "latin1"):
                try:
                    txt = raw.decode(enc)
                    break
                except UnicodeDecodeError:
                    continue
            else:
                continue
            for ref in QUOTED.findall(txt):
                r = ref.strip()
                if not EXT.search(r) or r.startswith("http"):
                    continue
                if os.path.exists(os.path.join(dirpath, r)) or os.path.exists(os.path.join(VEH, r)):
                    continue
                if os.path.exists(os.path.join(OMSI, r.replace("/", "\\"))):
                    continue
                base = os.path.basename(r.replace("/", "\\"))
                if base and base.lower() in idx:
                    fixed += 1
                    continue
                if len(base) <= 1:
                    continue  # variable-built names like ".wav"
                real_missing[r].add(os.path.relpath(p, VEH))
    print("resolved-by-basename (path style only):", fixed)
    print("really absent:", len(real_missing))
    for ref, where in sorted(real_missing.items()):
        print(f"  {ref}   <- {', '.join(sorted(where)[:2])}")


if __name__ == "__main__":
    main()
