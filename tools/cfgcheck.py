# -*- coding: utf-8 -*-
"""Check bare (unquoted) file references inside .cfg / .bus files, which OMSI resolves relatively."""
import os
import re
import sys
from collections import defaultdict
OMSI_ROOT = os.environ.get("OMSI_ROOT") or os.getcwd()

VEH = sys.argv[1] if len(sys.argv) > 1 else os.path.join(OMSI_ROOT, "Vehicles", "SKM6126 series")
OMSI = sys.argv[2] if len(sys.argv) > 2 else OMSI_ROOT
LINE = re.compile(r'^\s*([^\[\]"][^"\r\n]*?\.(o3d|dds|bmp|tga|png|wav|ogg|osc|sco|cfg|hof|org|cti))\s*$', re.I)
TEXT_EXT = (".cfg", ".bus", ".sco")


def ci(paths):
    for p in paths:
        if os.path.exists(p):
            return p
        d, b = os.path.dirname(p), os.path.basename(p)
        if os.path.isdir(d):
            for x in os.listdir(d):
                if x.lower() == b.lower():
                    return os.path.join(d, x)
    return None


def main():
    missing = defaultdict(set)
    total = 0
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
            for line in txt.splitlines():
                m = LINE.match(line)
                if not m:
                    continue
                ref = m.group(1).strip()
                if not ref or ref.startswith(";"):
                    continue
                total += 1
                cands = [os.path.join(dirpath, ref), os.path.join(VEH, ref),
                         os.path.join(VEH, "Model", ref), os.path.join(VEH, "Texture", ref),
                         os.path.join(VEH, "Sound", ref), os.path.join(OMSI, ref),
                         os.path.join(OMSI, "Sounds", ref), os.path.join(OMSI, "Sound", ref),
                         os.path.join(dirpath, "..", ref), os.path.join(dirpath, "..", "..", ref),
                         os.path.join(dirpath, "..", "..", "..", ref)]
                if ci(cands):
                    continue
                missing[ref].add(os.path.relpath(p, VEH))
    print("bare refs checked:", total)
    print("missing:", len(missing))
    for ref, where in sorted(missing.items()):
        print(f"  {ref}   <- {', '.join(sorted(where)[:2])}")


if __name__ == "__main__":
    main()
