// Compile as a separate console test program. Only writes to a new scratch folder.
using System;
using System.IO;
using System.Drawing;
using System.Linq;
using System.Collections.Generic;
using System.Windows.Forms;
using F = ToggleFiles;

internal static class SetupTests
{
    static string source, win, scratch;
    static int checks;
    static void Check(bool success, string name)
    {
        if (!success) throw new Exception(name);
        checks++;
    }

    static void Refuses(Action action, string reason)
    {
        try { action(); }
        catch (IOException e)
        {
            Check(e.Message.Contains(reason), "Expected " + reason + ", got " + e.Message);
            return;
        }
        throw new Exception("Expected refusal for " + reason);
    }

    static string Local(string name) { return F.Safe(win, name); }
    static void Write(string name, string text)
    {
        string path = Local(name);
        Directory.CreateDirectory(Path.GetDirectoryName(path));
        File.WriteAllText(path, text);
    }
    static List<F.Change> Plan(bool remove = false) { return F.Plan(win, source, remove); }
    static void Apply(bool remove = false) { F.Apply(win, source, Plan(remove)); }
    static void Fresh(string name)
    {
        win = F.Safe(scratch, name + @"\Silver Palace\SilverPalace\Binaries\Win64");
        Directory.CreateDirectory(win);
    }

    [STAThread]
    static void Main(string[] args)
    {
        source = Path.GetFullPath(args[0]);
        scratch = Path.GetFullPath(args[1]);
        var dir = new DirectoryInfo(scratch);
        Check(dir.Name == "sandbox" && dir.Parent.Name.StartsWith("setup-") && dir.Parent.Parent.Name == "dist" &&
              !dir.Exists && F.Safe(scratch, "") == scratch, "Unexpected test path");
        Fresh("fresh");
        Write(F.Game, "test exe");
        foreach (var root in new [] {win, Path.GetDirectoryName(Path.GetDirectoryName(win)),
                 Path.Combine(scratch, "fresh"), Path.Combine(scratch, "fresh", "Silver Palace")})
            Check(F.Resolve(root) == win, "Game path " + root);
        Refuses(() => F.VerifyGame(win), "build");
        Check(Plan().Count == 8 && Plan().Last().Name == "dwmapi.dll", "fresh plan");
        Check(Directory.GetFiles(win).Length == 1 && Directory.GetDirectories(win).Length == 0, "read-only check");
        Apply();
        foreach (var file in F.Payload) Check(F.Hash(Local(file.Key)) == file.Value, file.Key);
        Check(Plan().Count == 0 && F.EffectiveKey(win) == "F6", "idempotence");
        var ini = File.ReadAllText(Local(F.Settings));
        Check(ini.Contains("HookGameViewportClientTick = 0") && ini.Contains("HookEngineTick = 1"), "standalone defaults");
        const string saved = @"ue4ss\Mods\FadeToggle\Censor.txt";
        const string unrelated = @"ue4ss\Mods\Other\enabled.txt";
        Write(saved, "0");
        Write(unrelated, "test");
        Write(F.Key, "F10\r\n");
        Write(F.Settings, ini.Replace("HookGameViewportClientTick = 0", "HookGameViewportClientTick = 1"));
        Write(F.List, "CameraUnlock : 0\r\nOther : 1\r\n");
        Check(F.EffectiveKey(win) == "F10" && Plan().Count == 0, "existing custom setup");
        var keep = new [] {F.List, F.Settings, saved, unrelated, F.Key, "dwmapi.dll", @"ue4ss\UE4SS.dll"}.ToDictionary(n => n, n => F.Hash(Local(n)));
        Apply(true);
        Check(!File.Exists(Local(F.Driver)) && !File.Exists(Local(F.Marker)) && Plan(true).Count == 0, "remove");
        Check(Plan().Count == 2, "reinstall plan");
        Apply();
        foreach (var file in keep) Check(F.Hash(Local(file.Key)) == file.Value, "retained " + file.Key);
        foreach (var key in new [] {"F7","F8","f7\r\n","invalid"})
        {
            Write(F.Key, key);
            Check(F.EffectiveKey(win) == "F6", "reserved key " + key);
        }
        Write(F.Driver, "modified");
        Refuses(() => Plan(), "edited");
        Refuses(() => Plan(true), "edited");
        Check(File.Exists(Local(F.Marker)), "partial removal");
        foreach (var conflict in new Dictionary<string,string> {
            { @"ue4ss\Mods\CenteredCamera\Scripts\main.lua", "Camera+" },
            { @"ue4ss\Mods\CenteredCamera\enabled.txt", "Camera+" },
            { @"ue4ss\Mods\CameraUnlock\enabled.txt", "CameraUnlock" },
            { "override.txt", "layout" }, { "dwmapi.dll", "edited" }, { @"ue4ss\UE4SS.dll", "edited" }
        })
        {
            Fresh("conflict" + checks);
            Write(conflict.Key, "other file");
            Refuses(() => Plan(), conflict.Value);
            Check(File.ReadAllText(Local(conflict.Key)) == "other file", "unmodified " + conflict.Key);
        }
        Fresh("config");
        Write(F.List, " CenteredCamera : 1 ; test");
        Refuses(() => Plan(), "Camera+");
        Write(F.List, "cameraunlock:1");
        Refuses(() => Plan(), "CameraUnlock");
        Write(F.List, "FadeToggle : 0");
        Refuses(() => Plan(), "disabled");
        Write(F.List, "; CameraUnlock : 1");
        Write(F.Settings, "HookEngineTick = 0");
        Refuses(() => Plan(), "HookEngineTick");
        Write(F.Settings, "ModsFolderPath = elsewhere");
        Refuses(() => Plan(), "ModsFolderPath");

        Fresh("corrupt");
        string broken = F.Safe(scratch, "bad-payload");
        foreach (var name in F.Payload.Keys)
        {
            string target = F.Safe(broken, name);
            Directory.CreateDirectory(Path.GetDirectoryName(target));
            File.Copy(F.Safe(source, name), target);
        }
        File.WriteAllText(F.Safe(broken, "dwmapi.dll"), "wrong bytes");
        Refuses(() => F.Plan(win, broken, false), "installer file");
        Refuses(() => F.Apply(win, broken, Plan()), "rolled back");
        Check(!Directory.EnumerateFiles(win, "*", SearchOption.AllDirectories).Any(), "failed installation rollback");

        if (args.Length > 2)
        {
            Fresh("upgrade");
            Check(F.Hash(args[2]) == F.Previous, "v0.1.0 fixture");
            Write(F.Key, "F7\r\n");
            Write(saved, "0");
            Directory.CreateDirectory(Path.GetDirectoryName(Local(F.Driver)));
            File.Copy(args[2], Local(F.Driver));
            Refuses(() => F.Apply(win, broken, Plan()), "rolled back");
            Check(F.Hash(Local(F.Driver)) == F.Previous && !File.Exists(Local(F.Marker)), "upgrade rollback");
            Apply();
            Check(F.Hash(Local(F.Driver)) == F.Payload[F.Driver] && F.EffectiveKey(win) == "F6" &&
                  File.ReadAllText(Local(saved)) == "0" && File.ReadAllText(Local(F.Key)) == "F7\r\n", "v0.1.0 upgrade");
        }
        Console.WriteLine("Passed " + checks + " setup checks.");
        if (Environment.GetEnvironmentVariable("TOGGLE_PREVIEW") == "1")
        {
            Application.EnableVisualStyles();
            using (var form = new Setup())
            using (var image = new Bitmap(form.Width, form.Height))
            {
                // Render each control off-screen without showing or activating the window.
                form.PerformLayout();
                form.DrawToBitmap(image, new Rectangle(0, 0, form.Width, form.Height));
                var inset = form.PointToScreen(Point.Empty);
                foreach (Control child in form.Controls)
                {
                    var rect = child.Bounds;
                    rect.Offset(inset.X - form.Left, inset.Y - form.Top);
                    child.DrawToBitmap(image, rect);
                }
                image.Save(F.Safe(scratch, "preview.png"), System.Drawing.Imaging.ImageFormat.Png);
            }
        }
        // Optional read-only check. Never pass an actual game path to Apply.
        string live = Environment.GetEnvironmentVariable("TOGGLE_CHECK_GAME");
        if (!String.IsNullOrWhiteSpace(live))
        {
            var path = F.Resolve(live);
            F.VerifyGame(path);
            Console.WriteLine("Live game hash matches. Read-only check follows.");
            try { Console.WriteLine("Proposed file changes: " + F.Plan(path, source, false).Count); }
            catch (IOException ex) { Console.WriteLine("Installation blocked: " + ex.Message); }
        }
    }
}
