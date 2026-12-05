# -*- coding: utf-8 -*-
"""Check that every file referenced by the installed SKM6126 .bus definitions exists."""
import os
import re
import sys
import glob
OMSI_ROOT = os.environ.get("OMSI_ROOT") or os.getcwd()

ROOT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(OMSI_ROOT, "Vehicles", "SKM6126 series")
PAT = re.compile(r"\.(cfg|osc|org|hof|bmp|dds|o3d|wav|txt|bus|sco)\s*$", re.I)


def main():
    total_missing = 0
    for bus in sorted(glob.glob(os.path.join(ROOT, "*.bus"))):
        txt = open(bus, encoding="utf-8-sig", errors="replace").read()
        refs = []
        current = None
        for line in txt.splitlines():
            s = line.strip()
            if not s or s.startswith(";"):
                continue
            if s.startswith("[") and s.endswith("]"):
                current = s.lower()
                continue
            if current in ("[sound]", "[sound_ai]", "[model]", "[paths]", "[passengercabin]",
                           "[number]", "[varnamelist]", "[stringvarlist]", "[script]",
                           "[constfile]", "[texttexture]", "[friendlyname]", "[description]"):
                if PAT.search(s):
                    refs.append(s.replace("/", "\\"))
        missing = []
        for r in refs:
            p = os.path.join(ROOT, r)
            if os.path.exists(p):
                continue
            d, b = os.path.dirname(p), os.path.basename(p)
            if os.path.isdir(d) and any(x.lower() == b.lower() for x in os.listdir(d)):
                continue
            missing.append(r)
        total_missing += len(missing)
        print(f"{os.path.basename(bus):24s} refs={len(refs):3d} missing={missing if missing else 'none'}")
    print("total missing:", total_missing)
    return 0 if total_missing == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
