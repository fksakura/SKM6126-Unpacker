# -*- coding: utf-8 -*-
"""Match every existing announcement wav against the mp3 sources by duration."""
import os
import subprocess
import sys
OMSI_ROOT = os.environ.get("OMSI_ROOT") or os.getcwd()

MP3 = r"C:\om_ann\20\its_ape_mp3"
WAV = os.path.join(OMSI_ROOT, "Vehicles", "Announcements", "ShangHai City")


def dur(p):
    try:
        out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                              "-of", "csv=p=0", p], capture_output=True, text=True, timeout=30)
        return float(out.stdout.strip())
    except Exception:
        return None


def main():
    mp3s = {}
    for n in sorted(os.listdir(MP3)):
        if n.lower().endswith(".mp3"):
            d = dur(os.path.join(MP3, n))
            if d:
                mp3s[n[:-4]] = d
    wavs = {}
    for n in sorted(os.listdir(WAV)):
        if n.lower().endswith(".wav") and n.startswith("20 "):
            d = dur(os.path.join(WAV, n))
            if d:
                wavs[n[:-4]] = d

    print(f"mp3 sources: {len(mp3s)}   existing wav: {len(wavs)}")
    used = {}
    unmatched = []
    for name, d in sorted(wavs.items()):
        best, diff = None, 1e9
        for k, v in mp3s.items():
            if k in used:
                continue
            if abs(v - d) < diff:
                best, diff = k, abs(v - d)
        if best and diff < 0.35:
            used[best] = name
            print(f"  {name:42s} <= {best:12s}  {d:8.3f} ~ {mp3s[best]:8.3f}")
        else:
            unmatched.append((name, d, best, diff))
    print()
    print("unmatched wav:", len(unmatched))
    for name, d, best, diff in unmatched:
        print(f"  {name} ({d:.3f})  closest {best} diff={diff:.3f}")
    print()
    print("unused mp3:", len([k for k in mp3s if k not in used]))
    for k in sorted(mp3s):
        if k not in used:
            print("  ", k, f"{mp3s[k]:.3f}")


if __name__ == "__main__":
    main()
