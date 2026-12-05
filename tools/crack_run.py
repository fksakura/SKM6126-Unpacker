# -*- coding: utf-8 -*-
"""
SKM6126 系列 OMSI 车包 — 离线激活器绕过

用法:
    python tools\\crack_run.py --root "E:\\OMSI 2"
    python tools\\crack_run.py --root "E:\\OMSI 2" --activator "D:\\pack\\SKM6126激活程序.exe"
    python tools\\crack_run.py --root "E:\\OMSI 2" --keep

    --root        OMSI 内容根目录（含 Vehicles\\ 的那一层）；也可用环境变量 OMSI_ROOT
    --activator   激活程序路径；默认在 root 和 bin 目录里找 *激活*.exe
    --keep        完成后不关闭激活程序

原理见 docs/HOW_IT_WORKS.md。
"""
import argparse
import ctypes
import ctypes.wintypes as w
import os
import subprocess
import sys
import time

u32 = ctypes.windll.user32
ENUMPROC = ctypes.WINFUNCTYPE(ctypes.c_bool, w.HWND, w.LPARAM)

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
BIN = os.path.join(REPO, "bin")


def wtext(h):
    n = u32.GetWindowTextLengthW(h) + 2
    b = ctypes.create_unicode_buffer(n)
    u32.GetWindowTextW(h, b, n)
    return b.value


def wcls(h):
    b = ctypes.create_unicode_buffer(256)
    u32.GetClassNameW(h, b, 256)
    return b.value


def pid_of(h):
    p = w.DWORD(0)
    u32.GetWindowThreadProcessId(h, ctypes.byref(p))
    return p.value


def kids(h):
    out = []

    def cb(c, l):
        out.append(c)
        return True

    u32.EnumChildWindows(h, ENUMPROC(cb), 0)
    return out


def tops(pid, visible=True):
    out = []

    def cb(h, l):
        if pid_of(h) == pid and (visible is None or bool(u32.IsWindowVisible(h)) == visible):
            out.append(h)
        return True

    u32.EnumWindows(ENUMPROC(cb), 0)
    return out


def set_text(h, s):
    u32.SendMessageW(h, 0x000C, 0, ctypes.c_wchar_p(s))


def click(h):
    u32.SendMessageW(h, 0x00F5, 0, 0)


def find_activator(dirs):
    """Look for the activator exe in the given directories."""
    for d in dirs:
        if not d or not os.path.isdir(d):
            continue
        for name in sorted(os.listdir(d)):
            low = name.lower()
            if low.endswith(".exe") and ("activator" in low or "激活" in name):
                return os.path.join(d, name)
    return None


def main():
    ap = argparse.ArgumentParser(add_help=True)
    ap.add_argument("--root", default=os.environ.get("OMSI_ROOT", ""),
                    help="OMSI content root (contains Vehicles\\)")
    ap.add_argument("--activator", default="", help="path to the activator exe")
    ap.add_argument("--keep", action="store_true", help="keep the activator running")
    ap.add_argument("root_pos", nargs="?", default="", help=argparse.SUPPRESS)
    a = ap.parse_args()

    root = (a.root or a.root_pos).rstrip("\\")
    if not root:
        print("[!] --root is required (or set OMSI_ROOT)")
        return 1
    if not os.path.isdir(root):
        print("[!] root does not exist:", root)
        return 1
    omsi_root = root + "\\"

    act = a.activator or find_activator([root, BIN, REPO, os.getcwd()])
    if not act or not os.path.exists(act):
        print("[!] activator exe not found; pass it with --activator")
        return 1

    for need in ("inject.exe", "stub.dll", "Dumper.dll"):
        p = os.path.join(BIN, need)
        if not os.path.exists(p):
            print("[!] missing %s — run build.cmd first" % p)
            return 1

    print("[*] activator:", act)
    print("[*] OMSI root:", omsi_root)
    print("[*] bin:", BIN)

    for f in ("result.txt", "stub_hr.txt", "dump_out.txt", "dump_out.txt.err"):
        p = os.path.join(BIN, f)
        if os.path.exists(p):
            os.remove(p)

    p = subprocess.Popen([act], cwd=os.path.dirname(act))
    pid = p.pid
    seen = set()
    injected = False
    t0 = time.time()
    result = os.path.join(BIN, "dump_out.txt")
    hr_log = os.path.join(BIN, "stub_hr.txt")

    while time.time() - t0 < 180:
        time.sleep(0.6)

        for h in tops(pid, True):
            k, tx = wcls(h), wtext(h)
            if k != "#32770" or h in seen:
                continue
            seen.add(h)
            msgs = [wtext(c) for c in kids(h) if wcls(c) == "Static" and wtext(c)]
            print("[dialog]", tx, msgs)
            if "请选择OMSI主程序" in tx or "OMSI" in tx:
                target = ""
                for exe in ("openomsi.exe", "OMSI.exe", "OMSI2.exe"):
                    cand = os.path.join(omsi_root, exe)
                    if os.path.exists(cand):
                        target = cand
                        break
                for c in kids(h):
                    if wcls(c) == "Edit" and u32.GetDlgCtrlID(c) == 1148 and target:
                        set_text(c, target)
                for c in kids(h):
                    if wcls(c) == "Button" and u32.GetDlgCtrlID(c) == 1:
                        click(c)
                if target:
                    print("[*] OMSI executable:", target)
            else:
                for c in kids(h):
                    if wcls(c) == "Button" and (wtext(c).startswith("确定") or wtext(c) == "OK"):
                        click(c)

        if not injected:
            forms = [h for h in tops(pid, True) if "WindowsForms10.Window.8" in wcls(h)]
            if forms:
                print("[*] main window ready, injecting ...")
                r = subprocess.run(
                    [os.path.join(BIN, "inject.exe"), str(pid), os.path.join(BIN, "stub.dll")],
                    capture_output=True, text=True)
                print("[*] inject:", (r.stdout or "").strip() or r.returncode)
                injected = True

        if injected and (os.path.exists(result) or os.path.exists(result + ".err")):
            time.sleep(1)
            if os.path.exists(result):
                txt = open(result, encoding="utf-8", errors="replace").read()
                print("\n===== result =====")
                print(txt)
                if "FAIL" in txt or "MISSING" in txt:
                    print("[!] some steps failed, see the log above")
                    return 2
                print("[+] done: .bus written, models decrypted, gate images made")
            else:
                print("[!] Dumper failed, log:")
                print(open(result + ".err", encoding="utf-8", errors="replace").read())
                return 2
            if not a.keep:
                subprocess.run(["taskkill", "/F", "/PID", str(pid)], capture_output=True)
            return 0

    print("[!] timeout waiting for the dump")
    return 3


if __name__ == "__main__":
    sys.exit(main())
