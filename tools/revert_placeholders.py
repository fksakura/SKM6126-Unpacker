# -*- coding: utf-8 -*-
"""Remove the stand-in assets created by fill_missing.py (keeps real files copied from other vehicles)."""
import os
OMSI_ROOT = os.environ.get("OMSI_ROOT") or os.getcwd()

VEH = os.path.join(OMSI_ROOT, "Vehicles", "SKM6126 series")

FAKE = [
    r"Script System\LCD Bus Displays\Texture\End.bmp",
    r"Script System\LCD Bus Displays\Texture\Loading.bmp",
    r"Script System\LCD Bus Displays\Texture\Nopower.bmp",
    r"Script System\LCD Bus Displays\Texture\Station.bmp",
    r"Script System\LCD Bus Displays\Texture\Welcome.bmp",
    r"Script System\LCD Bus Displays\Texture\s1a.bmp",
    r"Script System\LCD Bus Displays\Texture\s1b.bmp",
    r"Script System\LCD Bus Displays\Texture\s2.bmp",
    r"Script System\LED Bus Displays(Out side)\B\Texture\Fangxiang.bmp",
    r"Script System\LED Bus Displays(Out side)\B\Texture\Fangxiang - 0.bmp",
    r"Script System\LED Bus Displays(Out side)\B\Texture\Full load.png",
    r"Script System\LED Bus Displays(Out side)\B\Texture\init.png",
    r"Step_01.wav", r"Step_02.wav", r"Step_03.wav", r"Step_04.wav", r"Step_05.wav",
    r"Sound\Step_01.wav", r"Sound\Step_02.wav", r"Sound\Step_03.wav",
    r"Sound\Step_04.wav", r"Sound\Step_05.wav",
    r"Sound\door sound\change.wav",
    r"Sound\overspeed.wav",
    r"Texture\glass.dds",
]


def main():
    removed = kept = 0
    for rel in FAKE:
        p = os.path.join(VEH, rel)
        if os.path.exists(p):
            os.remove(p)
            removed += 1
        else:
            kept += 1
    # drop now-empty directories we created
    for rel in (r"Script System\LCD Bus Displays\Texture",
                r"Sound\door sound"):
        d = os.path.join(VEH, rel)
        try:
            if os.path.isdir(d) and not os.listdir(d):
                os.rmdir(d)
        except OSError:
            pass
    print(f"removed stand-ins: {removed}, already absent: {kept}")
    print("kept real files: OMSI\\Sounds\\WetLane_1.wav, WetLane_2.wav (copied from SBB5105GP-3)")


if __name__ == "__main__":
    main()
