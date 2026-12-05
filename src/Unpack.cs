// Unpack.exe — one-click runner for the SKM6126 unpacker.
//
// Starts the activator, fills in the OMSI folder in its file dialog, injects
// stub.dll once the main window is up, waits for Dumper.dll to report, then
// closes the activator.
//
// Compiled as x86: the activator is a 32-bit process and CreateRemoteThread
// has to hand it a 32-bit LoadLibrary.
//
// Unlicense — public domain.

using System;
using System.Diagnostics;
using System.IO;
using System.Runtime.InteropServices;
using System.Text;
using System.Threading;

internal static class Program
{
    // ---- Win32 ----
    [DllImport("user32.dll", CharSet = CharSet.Unicode)]
    static extern int GetWindowTextW(IntPtr h, StringBuilder s, int n);

    [DllImport("user32.dll", CharSet = CharSet.Unicode)]
    static extern int GetWindowTextLengthW(IntPtr h);

    [DllImport("user32.dll", CharSet = CharSet.Unicode)]
    static extern int GetClassNameW(IntPtr h, StringBuilder s, int n);

    [DllImport("user32.dll")]
    static extern uint GetWindowThreadProcessId(IntPtr h, out uint pid);

    [DllImport("user32.dll")]
    static extern bool IsWindowVisible(IntPtr h);

    [DllImport("user32.dll")]
    static extern bool EnumWindows(EnumProc cb, IntPtr p);

    [DllImport("user32.dll")]
    static extern bool EnumChildWindows(IntPtr parent, EnumProc cb, IntPtr p);

    [DllImport("user32.dll", CharSet = CharSet.Unicode)]
    static extern IntPtr SendMessageW(IntPtr h, uint msg, IntPtr w, string l);

    [DllImport("user32.dll")]
    static extern IntPtr SendMessageW(IntPtr h, uint msg, IntPtr w, IntPtr l);

    [DllImport("user32.dll")]
    static extern int GetDlgCtrlID(IntPtr h);

    delegate bool EnumProc(IntPtr h, IntPtr p);

    [DllImport("kernel32.dll", SetLastError = true)]
    static extern IntPtr OpenProcess(uint access, bool inherit, uint pid);

    [DllImport("kernel32.dll", SetLastError = true)]
    static extern IntPtr VirtualAllocEx(IntPtr proc, IntPtr addr, IntPtr size, uint type, uint protect);

    [DllImport("kernel32.dll", SetLastError = true)]
    static extern bool WriteProcessMemory(IntPtr proc, IntPtr addr, byte[] buf, IntPtr size, out IntPtr written);

    [DllImport("kernel32.dll", SetLastError = true)]
    static extern IntPtr CreateRemoteThread(IntPtr proc, IntPtr attr, IntPtr stack,
                                            IntPtr start, IntPtr param, uint flags, out uint id);

    [DllImport("kernel32.dll", CharSet = CharSet.Unicode, SetLastError = true)]
    static extern IntPtr GetModuleHandleW(string name);

    [DllImport("kernel32.dll", CharSet = CharSet.Unicode, SetLastError = true)]
    static extern IntPtr LoadLibraryW(string name);

    [DllImport("kernel32.dll", CharSet = CharSet.Ansi, SetLastError = true)]
    static extern IntPtr GetProcAddress(IntPtr mod, string name);

    [DllImport("kernel32.dll")]
    static extern uint WaitForSingleObject(IntPtr h, uint ms);

    [DllImport("kernel32.dll")]
    static extern bool CloseHandle(IntPtr h);

    const uint PROCESS_ALL_ACCESS = 0x1F0FFF;
    const uint MEM_COMMIT_RESERVE = 0x3000;
    const uint PAGE_READWRITE = 0x04;
    const uint WM_SETTEXT = 0x000C;
    const uint BM_CLICK = 0x00F5;
    const int GWL_ID_EDIT = 1148;
    const int IDOK = 1;

    static string Text(IntPtr h)
    {
        int n = GetWindowTextLengthW(h) + 2;
        var sb = new StringBuilder(n);
        GetWindowTextW(h, sb, n);
        return sb.ToString();
    }

    static string Cls(IntPtr h)
    {
        var sb = new StringBuilder(256);
        GetClassNameW(h, sb, 256);
        return sb.ToString();
    }

    static uint PidOf(IntPtr h)
    {
        uint pid;
        GetWindowThreadProcessId(h, out pid);
        return pid;
    }

    static System.Collections.Generic.List<IntPtr> Children(IntPtr parent)
    {
        var list = new System.Collections.Generic.List<IntPtr>();
        EnumChildWindows(parent, (h, p) => { list.Add(h); return true; }, IntPtr.Zero);
        return list;
    }

    static System.Collections.Generic.List<IntPtr> Tops(uint pid)
    {
        var list = new System.Collections.Generic.List<IntPtr>();
        EnumWindows((h, p) =>
        {
            if (PidOf(h) == pid && IsWindowVisible(h)) list.Add(h);
            return true;
        }, IntPtr.Zero);
        return list;
    }

    static bool Inject(uint pid, string dll, out string log)
    {
        log = "";
        IntPtr hProc = OpenProcess(PROCESS_ALL_ACCESS, false, pid);
        if (hProc == IntPtr.Zero) { log = "OpenProcess failed: " + Marshal.GetLastWin32Error(); return false; }

        byte[] bytes = Encoding.Unicode.GetBytes(dll + "\0");
        IntPtr remote = VirtualAllocEx(hProc, IntPtr.Zero, (IntPtr)bytes.Length, MEM_COMMIT_RESERVE, PAGE_READWRITE);
        if (remote == IntPtr.Zero) { log = "VirtualAllocEx failed: " + Marshal.GetLastWin32Error(); CloseHandle(hProc); return false; }

        IntPtr written;
        if (!WriteProcessMemory(hProc, remote, bytes, (IntPtr)bytes.Length, out written))
        {
            log = "WriteProcessMemory failed: " + Marshal.GetLastWin32Error();
            CloseHandle(hProc);
            return false;
        }

        IntPtr kernel32 = GetModuleHandleW("kernel32.dll");
        if (kernel32 == IntPtr.Zero) kernel32 = LoadLibraryW("kernel32.dll");
        IntPtr loadLib = kernel32 == IntPtr.Zero ? IntPtr.Zero : GetProcAddress(kernel32, "LoadLibraryW");
        if (loadLib == IntPtr.Zero)
        {
            log = "GetProcAddress(LoadLibraryW) failed: kernel32=0x" + kernel32.ToInt64().ToString("X")
                  + " err=" + Marshal.GetLastWin32Error();
            CloseHandle(hProc);
            return false;
        }

        uint tid;
        IntPtr th = CreateRemoteThread(hProc, IntPtr.Zero, IntPtr.Zero, loadLib, remote, 0, out tid);
        if (th == IntPtr.Zero) { log = "CreateRemoteThread failed: " + Marshal.GetLastWin32Error(); CloseHandle(hProc); return false; }

        WaitForSingleObject(th, 20000);
        CloseHandle(th);
        CloseHandle(hProc);
        log = "LoadLibraryW returned";
        return true;
    }

    static void Fail(string msg)
    {
        Console.WriteLine("[!] " + msg);
        Console.WriteLine();
        Console.Write("按回车退出 ...");
        Console.ReadLine();
        Environment.Exit(1);
    }

    static int Main(string[] args)
    {
        Console.OutputEncoding = Encoding.UTF8;
        string here = AppDomain.CurrentDomain.BaseDirectory;
        string bin = Path.Combine(here, "bin");
        if (!Directory.Exists(bin)) bin = here;

        Console.WriteLine("SKM6126 Unpacker");
        Console.WriteLine("================");

        // 1. OMSI root
        string root = args.Length > 0 ? args[0] : "";
        if (root.Length == 0)
        {
            Console.Write("OMSI 根目录（含 Vehicles\\ 那一层）: ");
            root = (Console.ReadLine() ?? "").Trim('"', ' ');
        }
        root = root.TrimEnd('\\');
        if (!Directory.Exists(root)) Fail("目录不存在: " + root);

        // 2. locate the pieces
        string inject = Path.Combine(bin, "inject.exe");
        string stub = Path.Combine(bin, "stub.dll");
        string dumper = Path.Combine(bin, "Dumper.dll");
        foreach (var f in new[] { inject, stub, dumper })
            if (!File.Exists(f)) Fail("缺少文件: " + f);

        // 3. locate the activator
        string act = null;
        string actArg = null;
        for (int i = 0; i < args.Length - 1; i++)
            if (args[i] == "--activator") actArg = args[i + 1];
        if (actArg != null && File.Exists(actArg)) act = actArg;

        if (act == null)
        {
            string up1 = Path.GetDirectoryName(here.TrimEnd('\\'));
            string up2 = up1 == null ? null : Path.GetDirectoryName(up1);
            var searchDirs = new System.Collections.Generic.List<string>();
            foreach (var d in new[] { root, here, bin, Directory.GetCurrentDirectory(), up1, up2 })
                if (!string.IsNullOrEmpty(d) && Directory.Exists(d)) searchDirs.Add(d);

            foreach (var dir in searchDirs)
            {
                foreach (var f in Directory.GetFiles(dir, "*.exe"))
                {
                    var name = Path.GetFileName(f).ToLowerInvariant();
                    if (name.Contains("activator") || name.Contains("激活")) { act = f; break; }
                }
                if (act != null) break;
            }
        }
        if (act == null) Fail("找不到激活程序（*激活*.exe），用 --activator \"路径\" 指定，或把它放到本程序旁边");

        Console.WriteLine("激活程序 : " + act);
        Console.WriteLine("OMSI 根  : " + root);

        // 4. clean leftovers
        foreach (var f in new[] { "dump_out.txt", "dump_out.txt.err", "stub_hr.txt", "result.txt" })
        {
            var p = Path.Combine(bin, f);
            if (File.Exists(p)) File.Delete(p);
        }

        var proc = Process.Start(new ProcessStartInfo(act) { WorkingDirectory = Path.GetDirectoryName(act) });
        uint pid = (uint)proc.Id;

        var seen = new System.Collections.Generic.HashSet<IntPtr>();
        bool injected = false;
        var sw = Stopwatch.StartNew();
        string result = Path.Combine(bin, "dump_out.txt");

        while (sw.Elapsed.TotalSeconds < 180)
        {
            Thread.Sleep(600);

            foreach (var h in Tops(pid))
            {
                if (Cls(h) != "#32770" || seen.Contains(h)) continue;
                seen.Add(h);

                string title = Text(h);
                Console.WriteLine("[对话框] " + title);

                if (title.Contains("OMSI") || title.Contains("请选择"))
                {
                    string exe = null;
                    foreach (var cand in new[] { "openomsi.exe", "OMSI.exe", "OMSI2.exe" })
                    {
                        var p = Path.Combine(root, cand);
                        if (File.Exists(p)) { exe = p; break; }
                    }
                    foreach (var c in Children(h))
                    {
                        string cls = Cls(c);
                        int id = GetDlgCtrlID(c);
                        if (cls == "Edit" && id == GWL_ID_EDIT && exe != null)
                        {
                            SendMessageW(c, WM_SETTEXT, IntPtr.Zero, exe);
                            Console.WriteLine("[*] 已填写: " + exe);
                        }
                        else if (cls == "Button" && id == IDOK)
                        {
                            SendMessageW(c, BM_CLICK, IntPtr.Zero, IntPtr.Zero);
                        }
                    }
                }
                else
                {
                    foreach (var c in Children(h))
                    {
                        if (Cls(c) != "Button") continue;
                        string t = Text(c);
                        if (t.StartsWith("确定") || t == "OK")
                            SendMessageW(c, BM_CLICK, IntPtr.Zero, IntPtr.Zero);
                    }
                }
            }

            if (!injected)
            {
                foreach (var h in Tops(pid))
                {
                    if (!Cls(h).Contains("WindowsForms10.Window.8")) continue;
                    Console.WriteLine("[*] 主界面就绪，注入 ...");
                    string log;
                    if (Inject(pid, stub, out log)) Console.WriteLine("[*] " + log);
                    else Fail(log);
                    injected = true;
                    break;
                }
            }

            if (injected && (File.Exists(result) || File.Exists(result + ".err")))
            {
                Thread.Sleep(1000);
                if (File.Exists(result))
                {
                    Console.WriteLine();
                    Console.WriteLine(File.ReadAllText(result));
                    Console.WriteLine("[+] 完成");
                    if (Array.IndexOf(Environment.GetCommandLineArgs(), "--keep") < 0)
                    {
                        try { proc.Kill(); } catch { }
                    }
                    Console.WriteLine();
                    Console.Write("按回车退出 ...");
                    Console.ReadLine();
                    return 0;
                }
                Fail("Dumper 失败:\n" + File.ReadAllText(result + ".err"));
            }
        }

        Fail("超时，未得到结果");
        return 3;
    }
}
