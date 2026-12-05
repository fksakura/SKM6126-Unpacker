# -*- coding: utf-8 -*-
"""Verify the SKM6126 anti-piracy gate: does the vehicle actually run its frame loop?

The author ships AI.osc with no {frame}/{init} entry at all. The activator appends
gated blocks: the {init} block reads pixels out of Texture\\SummerSeason\\Summer and
compares the concatenated RGB bytes with a hash baked into the script; the {frame}
block only calls frame_call (the whole vehicle) when that comparison set test_test1 = 1.
"""
import os
import re
import sys

from PIL import Image
OMSI_ROOT = os.environ.get("OMSI_ROOT") or os.getcwd()

OMSI = sys.argv[1] if len(sys.argv) > 1 else OMSI_ROOT
VEH = os.path.join(OMSI, "Vehicles", "SKM6126 series")
AI = os.path.join(VEH, "Script System", "AI", "AI.osc")
IMG = os.path.join(OMSI, "Texture", "SummerSeason", "Summer")

INIT_BLOCK = re.compile(r"\{init\}(.*?)\{end\}", re.S)
FRAME_BLOCK = re.compile(r"\{frame\}(.*?)\{end\}", re.S)
PIX = re.compile(r"\d+\s+(\d+)\s+(\d+)\s+\(M\.V\.STReadPixel\)\s+\d+\s+\(M\.V\.STGet([RGB])\)")
HASH = re.compile(r'"(\d{8,24})"\s*\$=')


def main():
    if not os.path.exists(AI):
        print("[x] 缺少 AI.osc")
        return 1
    txt = open(AI, encoding="utf-8", errors="replace").read()

    inits = INIT_BLOCK.findall(txt)
    frames = FRAME_BLOCK.findall(txt)
    calls = txt.count("(M.L.frame_call)")
    print(f"AI.osc: {{init}} 段={len(inits)}  {{frame}} 段={len(frames)}  frame_call 调用点={calls}")

    ok = True
    if not frames:
        print("[x] 没有任何 {frame} 入口 —— 整车脚本不会跑，就是“点不着火”的状态")
        return 1
    if calls == 0:
        print("[x] 有 {frame} 但不调用 frame_call")
        ok = False
    for i, blk in enumerate(frames, 1):
        if "frame_call" not in blk:
            print(f"[{i}] {{frame}} 段没有调用 frame_call")
            ok = False
        if "(L.L.test_test1) 1 =" not in blk:
            print(f"[{i}] {{frame}} 段没有 test_test1 门控（等于无条件跑）")
    if not inits:
        print("[x] 没有 {init} 段 —— 系统不会初始化")
        return 1

    if not os.path.exists(IMG):
        print(f"[x] 缺少校验图 {IMG}")
        return 1
    im = Image.open(IMG).convert("RGB")
    print(f"校验图: {im.size}")

    for i, blk in enumerate(inits, 1):
        pix = PIX.findall(blk)
        m = HASH.search(blk)
        if not pix or not m:
            print(f"[{i}] 门控段解析失败 (像素={len(pix)} 哈希={bool(m)})")
            ok = False
            continue
        want = m.group(1)
        got = "".join(f"{im.getpixel((int(x), int(y)))[{'R': 0, 'G': 1, 'B': 2}[ch]]:02d}"
                      for x, y, ch in pix)
        same = got == want
        ok = ok and same
        coords = sorted({(int(x), int(y)) for x, y, _ in pix})
        print(f"[{i}] 坐标 {coords}\n     图={got}\n     脚本={want}   {'匹配' if same else '不匹配'}")
        if not same:
            print("     -> test_test1 = 0，frame_call 不执行")

    print()
    print("结论：门控通过，test_test1 = 1，Engine_Frame 等全部系统每帧执行 —— 能点火。"
          if ok else
          "结论：门控不通过，车辆不会进入主循环（点不着火）。重跑 crack_run.py 可修复。")
    return 0 if ok else 2


if __name__ == "__main__":
    sys.exit(main())
