using System;
using System.IO;
using System.Reflection;
using System.Text;
using System.Windows.Forms;

public class Dumper
{
    static StringBuilder log = new StringBuilder();
    static Type act, res, prog;
    static object inst;
    static BindingFlags bf = BindingFlags.Instance | BindingFlags.NonPublic | BindingFlags.Public;
    static BindingFlags sf = BindingFlags.Static | BindingFlags.NonPublic | BindingFlags.Public;

    static void W(string s) { log.AppendLine(s); }

    static object Call(string name, params object[] args)
    {
        var mi = act.GetMethod(name, bf);
        if (mi == null) { W("MISSING method " + name); return null; }
        try
        {
            var r = mi.Invoke(inst, args);
            W("OK " + name + " -> " + (r == null ? "null" : r.ToString()));
            return r;
        }
        catch (Exception e)
        {
            W("FAIL " + name + ": " + (e.InnerException ?? e).Message);
            return null;
        }
    }

    static object CallStatic(Type t, string name, params object[] args)
    {
        var mi = t.GetMethod(name, sf);
        if (mi == null) { W("MISSING static " + name); return null; }
        try
        {
            var r = mi.Invoke(null, args);
            W("OK static " + name);
            return r;
        }
        catch (Exception e)
        {
            W("FAIL static " + name + ": " + (e.InnerException ?? e).Message);
            return null;
        }
    }

    public static int Main(string arg)
    {
        try
        {
            foreach (var a in AppDomain.CurrentDomain.GetAssemblies())
                if (a.GetName().Name == "UniversalOfflineActivator")
                {
                    if (act == null) act = a.GetType("UniversalOfflineActivator.Activator");
                    if (res == null) res = a.GetType("UniversalOfflineActivator.Properties.Resources");
                    if (prog == null) prog = a.GetType("UniversalOfflineActivator.RegUtils");
                }
            foreach (Form f in Application.OpenForms)
                if (f.GetType().FullName == "UniversalOfflineActivator.Activator") inst = f;

            if (act == null || inst == null) { File.WriteAllText(arg, "init failed"); return 0; }

            string pluginRoot = (string)act.GetField("pluginRootPath", bf).GetValue(inst);
            string omsiRoot = (string)act.GetField("omsiRootPath", bf).GetValue(inst);
            string machineCode = (string)act.GetField("machineCode", bf).GetValue(inst);
            W("pluginRoot=" + pluginRoot);
            W("omsiRoot=" + omsiRoot);
            W("machineCode=" + machineCode);

            // ---- 1. write the .bus files straight out of the embedded resources ----
            foreach (var pair in new[] {
                new[]{"SKM6126BEVG5F","SKM6126BEVG5F.bus"},
                new[]{"SKM6126BEVG5L","SKM6126BEVG5L.bus"},
                new[]{"SKM6126BEVG5M","SKM6126BEVG5M.bus"},
                new[]{"SKM6106BEVG1","SKM6106BEVG1.bus"} })
            {
                var mi = res.GetMethod("get_" + pair[0], sf);
                if (mi == null) { W("no resource " + pair[0]); continue; }
                byte[] data = (byte[])mi.Invoke(null, null);
                File.WriteAllBytes(Path.Combine(pluginRoot, pair[1]), data);
                W("wrote " + pair[1] + " " + data.Length + "B");
            }

            // ---- 2. decrypt the model directories ----
            CallStatic(prog, "recursiveDecryptBasic", pluginRoot + "Model\\6126NJ\\");
            CallStatic(prog, "recursiveDecryptExtend", pluginRoot + "Model\\6126ZZ\\");
            CallStatic(prog, "recursiveDecryptExtend", pluginRoot + "Model\\6106SH\\");
            CallStatic(prog, "recursiveDecryptExtend", pluginRoot + "Model\\6126GZ\\");

            // ---- 3. activation image + AI.osc gate, self-consistent for any hash ----
            string hashCode = (string)Call("myHash", machineCode);
            W("hashCode=" + hashCode);
            if (!string.IsNullOrEmpty(hashCode))
            {
                Call("drawImgBasic", hashCode);
                Call("addVerifyBasic", pluginRoot + "Script System\\AI\\AI.osc", hashCode);
                Call("drawImgExtend", hashCode);
                Call("addVerifyExtend", pluginRoot + "Script System\\AI\\AI.osc", hashCode);
            }

            // ---- 4. machine code image ----
            CallStatic(prog, "writeFile", pluginRoot + "Texture\\Schedule.bmp", machineCode);

            // ---- 5. lock files so the activator itself agrees it is activated ----
            var dir = Path.GetDirectoryName(arg);
            File.WriteAllBytes(Path.Combine(dir == null ? "." : dir, "basic.lock"), new byte[] { 0 });
            File.WriteAllBytes(Path.Combine(dir == null ? "." : dir, "extended.lock"), new byte[] { 0 });

            File.WriteAllText(arg, log.ToString(), new UTF8Encoding(false));
        }
        catch (Exception e)
        {
            try { File.WriteAllText(arg + ".err", log.ToString() + "\n" + e); } catch { }
        }
        return 0;
    }
}
