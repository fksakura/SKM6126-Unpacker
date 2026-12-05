# -*- coding: utf-8 -*-
"""Merge the two patch zips into the OMSI tree, backing up anything that gets overwritten."""
import os
import shutil
import sys
import time
OMSI_ROOT = os.environ.get("OMSI_ROOT") or os.getcwd()

OMSI = OMSI_ROOT
P6106 = os.path.join(r"C:\om_patch\6106", "01_车辆补丁")
PREAL = os.path.join(r"C:\om_patch\real")
BACKUP = os.path.join(r"C:\om_patch", "backup_" + time.strftime("%Y%m%d_%H%M%S"))


def merge(src_root, strip=0, dry=False):
    copied = overwritten = added = 0
    for dirpath, _, files in os.walk(src_root):
        for name in files:
            src = os.path.join(dirpath, name)
            rel = os.path.relpath(src, src_root)
            parts = rel.split(os.sep)
            if len(parts) <= strip:
                continue
            rel = os.path.join(*parts[strip:])
            dst = os.path.join(OMSI, rel)
            if os.path.exists(dst):
                if os.path.samefile(src, dst):
                    continue
                if not dry:
                    b = os.path.join(BACKUP, rel)
                    os.makedirs(os.path.dirname(b), exist_ok=True)
                    shutil.copy2(dst, b)
                    shutil.copy2(src, dst)
                overwritten += 1
            else:
                if not dry:
                    os.makedirs(os.path.dirname(dst), exist_ok=True)
                    shutil.copy2(src, dst)
                added += 1
            copied += 1
    return copied, added, overwritten


def main():
    dry = "--dry" in sys.argv
    print("== 6106 累计修改补丁 ==")
    c, a, o = merge(P6106, 0, dry)
    print(f"  files={c} new={a} overwrite={o}")
    # real repaint patch lives under ".../OMSI 2/"
    base = PREAL
    for dirpath, dirnames, _ in os.walk(PREAL):
        for d in list(dirnames):
            if d.lower() == "omsi 2":
                base = os.path.join(dirpath, d)
                dirnames[:] = []
                break
    print("== 真实贴图补丁 ==", base)
    c, a, o = merge(base, 0, dry)
    print(f"  files={c} new={a} overwrite={o}")
    if not dry:
        print("backup dir:", BACKUP if os.path.isdir(BACKUP) else "(nothing overwritten)")


if __name__ == "__main__":
    main()
