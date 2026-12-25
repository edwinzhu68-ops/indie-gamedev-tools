// SPDX-License-Identifier: MIT
// Mutes only the programs you name in the Windows volume mixer. The system volume and every other program stay as they are.
//   MuteOnly.exe -Dir <folder>   mute every program whose .exe is inside this folder
//   MuteOnly.exe -Only <pid>     mute one process
//   -Parent <pid>   stop when this process exits      -Seconds <n>   stop after n seconds      -Log <file>   write down what was muted
// Without -Parent or -Seconds it runs until you stop it. It has to run in the same desktop session as the programs it mutes.
using System; using System.Text; using System.Collections.Generic; using System.Runtime.InteropServices;
public static class Mixer {
    // Windows Core Audio interfaces. Methods that are not used are only placeholders that keep the order right.
    [ComImport, Guid("BCDE0395-E52F-467C-8E3D-C4579291692E")] class DevEnum { }
    [ComImport, Guid("A95664D2-9614-4F35-A746-DE8DB63617E6"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
    interface IDevEnum { [PreserveSig] int EnumAudioEndpoints(int flow, int state, out IDevCol c); }
    [ComImport, Guid("0BD7A1BE-7A1A-44DB-8397-CC5392387B5E"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
    interface IDevCol { [PreserveSig] int GetCount(out int n); [PreserveSig] int Item(int i, out IDev d); }
    [ComImport, Guid("D666063F-1587-4E43-81F1-B948E807363F"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
    interface IDev { [PreserveSig] int Activate(ref Guid id, int ctx, IntPtr p, [MarshalAs(UnmanagedType.IUnknown)] out object o); }
    [ComImport, Guid("77AA99A0-1BD6-484F-8BC7-2C654C9A9B6F"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
    interface IMgr { [PreserveSig] int A(); [PreserveSig] int B(); [PreserveSig] int GetSessionEnumerator(out ISesEnum e); }
    [ComImport, Guid("E2F5BB11-0570-40CA-ACDD-3AA01277DEE8"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
    interface ISesEnum { [PreserveSig] int GetCount(out int n); [PreserveSig] int GetSession(int i, [MarshalAs(UnmanagedType.IUnknown)] out object s); }
    [ComImport, Guid("BFB7FF88-7239-4FC9-8FA2-07C950BE9C6D"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
    interface ISes2 { [PreserveSig] int a(); [PreserveSig] int b(); [PreserveSig] int c(); [PreserveSig] int d(); [PreserveSig] int e(); [PreserveSig] int f(); [PreserveSig] int g(); [PreserveSig] int h(); [PreserveSig] int i();
        [PreserveSig] int j(); [PreserveSig] int k(); [PreserveSig] int GetProcessId(out uint pid); }
    [ComImport, Guid("87CE5498-68D6-44E5-9215-6DA47EF883D8"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
    interface IVol { [PreserveSig] int SetMasterVolume(float v, ref Guid g); [PreserveSig] int GetMasterVolume(out float v); [PreserveSig] int SetMute([MarshalAs(UnmanagedType.Bool)] bool m, ref Guid g); [PreserveSig] int GetMute([MarshalAs(UnmanagedType.Bool)] out bool m); }
    [DllImport("kernel32.dll")] static extern IntPtr OpenProcess(int a, bool b, uint pid);
    [DllImport("kernel32.dll")] static extern bool CloseHandle(IntPtr h);
    [DllImport("kernel32.dll", CharSet = CharSet.Unicode)] static extern bool QueryFullProcessImageNameW(IntPtr h, int f, StringBuilder s, ref int n);
    static string PathOf(uint pid) { var h = OpenProcess(0x1000, false, pid); if (h == IntPtr.Zero) return ""; var s = new StringBuilder(1024); int n = 1024; QueryFullProcessImageNameW(h, 0, s, ref n); CloseHandle(h); return s.ToString(); }
    public static string[] Sweep(string dir, uint only) {
        var done = new List<string>(); var none = Guid.Empty; var mgr = typeof(IMgr).GUID; IDevCol col; int nd;
        if (((IDevEnum)new DevEnum()).EnumAudioEndpoints(0, 1, out col) != 0 || col.GetCount(out nd) != 0) return done.ToArray();
        for (int d = 0; d < nd; d++) {
            IDev dev; object o; ISesEnum se; int ns; if (col.Item(d, out dev) != 0 || dev.Activate(ref mgr, 23, IntPtr.Zero, out o) != 0) continue;
            if (((IMgr)o).GetSessionEnumerator(out se) != 0 || se.GetCount(out ns) != 0) continue;
            for (int i = 0; i < ns; i++) { object s; uint pid; bool m; if (se.GetSession(i, out s) != 0) continue; ((ISes2)s).GetProcessId(out pid); if (pid == 0 || (only != 0 && pid != only)) continue;
                var p = PathOf(pid); if (!p.StartsWith(dir, StringComparison.OrdinalIgnoreCase)) continue;
                var v = (IVol)s; v.GetMute(out m); if (!m) { v.SetMute(true, ref none); v.GetMute(out m); done.Add(pid + " " + (m ? "muted" : "FAILED") + " " + p); } }
        }
        return done.ToArray();
    }
}
public static class Program { public static int Main(string[] a) {
  string dir = "", log = ""; int parent = 0, only = 0, secs = 0;
  for (int i = 0; i + 1 < a.Length; i += 2) { var k = a[i].ToLower(); var v = a[i + 1]; if (k == "-dir") dir = v; else if (k == "-parent") parent = int.Parse(v); else if (k == "-only") only = int.Parse(v); else if (k == "-seconds") secs = int.Parse(v); else if (k == "-log") log = v; }
  if (only == 0 && dir == "") { Console.Error.WriteLine("Usage: MuteOnly.exe -Dir <folder> | -Only <pid>  [-Parent <pid>] [-Seconds <n>] [-Log <file>]"); return 2; }
  if (only == 0) dir = System.IO.Path.GetFullPath(dir).TrimEnd('\\') + "\\"; else dir = "";
  System.Diagnostics.Process who = null; if (parent != 0) { try { who = System.Diagnostics.Process.GetProcessById(parent); var h = who.Handle; } catch { return 0; } }
  var end = secs > 0 ? DateTime.Now.AddSeconds(secs) : DateTime.MaxValue;
  while (DateTime.Now < end && (who == null || !who.HasExited)) {
    try { foreach (var s in Mixer.Sweep(dir, (uint)only)) if (log != "") System.IO.File.AppendAllText(log, DateTime.Now.ToString("HH:mm:ss ") + s + "\r\n"); } catch { }
    GC.Collect(); System.Threading.Thread.Sleep(400); }
  return 0; } }
