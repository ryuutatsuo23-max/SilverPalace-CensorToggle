// Offline installer for the standalone Silver Palace Censor Toggle.
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Drawing;
using System.IO;
using System.Linq;
using System.Security.Cryptography;
using System.Text;
using System.Text.RegularExpressions;
using System.Windows.Forms;

[assembly: System.Reflection.AssemblyTitle("Silver Palace Censor Toggle Setup")]
[assembly: System.Reflection.AssemblyVersion("0.1.1.0")]

internal static class ToggleFiles
{
    internal const string Game = "SilverPalaceClient-Win64-Shipping.exe";
    const string GameHash = "A100D60C3FD46452060778BCB6931C290382A3A83080717EE4E717EEBCDA0B45";
    const string Mods = @"ue4ss\Mods\";
    const string Root = Mods + @"FadeToggle\";
    internal const string Driver = Root + @"Scripts\main.lua";
    internal const string Key = Root + "Hotkey.txt";
    internal const string Marker = Root + "enabled.txt";
    internal const string Settings = @"ue4ss\UE4SS-settings.ini";
    internal const string List = Mods + "mods.txt";
    internal const string Previous = "57AF8B35C0AF637736713B4542542707CCDB06C2B05B329376FDAF151A4FC9B3";

    // Install the loader entry last. All names are compile-time constants.
    internal static readonly Dictionary<string,string> Payload = new Dictionary<string,string> {
        { @"ue4ss\LICENSE", "99E1D8F8B7CB68E8B2313380AE3B0C8115E39DFBC443FCF21FD67AB74CE1D57E" },
        { @"ue4ss\UE4SS.dll", "3843D81A8280096B0DE3C750EEBF15507E374C250DC551CBF07E7BE7ACC1E2BA" },
        { Settings, "CB786B1391B55017A3D616B180FE2CB1641CE66471BFF6D49876B3DDA6429315" },
        { List, "F549E1E42377F75A3A0FA74FD57674FF4F749E0FAD223D9EAC21C30F3FCCEFB2" },
        { Key, "3DE2C3C059D723E702D8623996131F0CFDD4462895A2B41F34B7698598B92431" },
        { Driver, "3ED57B1E3204901B35D8DB07A001141E4C547711BCA8AFFA5CAB6C0A31E70EA8" },
        { Marker, "990BD43EA4E44CDE7AE65DB83E08520F6889D7E897B0B28E24214AEEE07F5A6E" },
        { "dwmapi.dll", "21FAFB3E49958E2B16721D57D5C1AF3EFCAAAE6D91A430BB6124A67E80F5FB42" }
    };

    internal static string Hash(string path)
    {
        using (var stream = File.OpenRead(path))
        using (var sha = SHA256.Create())
            return BitConverter.ToString(sha.ComputeHash(stream)).Replace("-", "");
    }

    // The relative names come exclusively from the table above. Refuse links
    // on either side of the copy, including existing parent directories.
    internal static string Safe(string folder, string name)
    {
        string full = Path.GetFullPath(Path.Combine(folder, name));
        if (full.StartsWith(@"\\") || full.IndexOf(':', 2) >= 0)
            throw new IOException("Use a local drive.");
        for (string p = full; p != null; p = Path.GetDirectoryName(p))
        {
            try {
                if ((File.GetAttributes(p) & FileAttributes.ReparsePoint) != 0)
                    throw new IOException("Select the real folder instead of a link.\n" + p);
            } catch (FileNotFoundException) {} catch (DirectoryNotFoundException) {}
        }
        return full;
    }

    internal static string Resolve(string input)
    {
        string path = input.Trim().Trim('"');
        if (!Regex.IsMatch(path, @"^[A-Za-z]:[\\/]")) throw new IOException("Please select the Silver Palace folder.");
        foreach (string sub in new [] { "", @"Binaries\Win64", @"SilverPalace\Binaries\Win64",
                                        @"Silver Palace\SilverPalace\Binaries\Win64" })
        {
            string dir = Path.Combine(path, sub);
            string exe = Safe(dir, Game);
            if (File.Exists(exe) && String.Equals(Path.GetFileName(Path.GetDirectoryName(exe)), "Win64",
                                                StringComparison.OrdinalIgnoreCase))
                return Path.GetDirectoryName(exe);
        }
        throw new IOException("Could not find " + Game + ". Select Silver Palace or its Binaries\\Win64 folder.");
    }

    internal static void VerifyGame(string win)
    {
        if (Hash(Safe(win, Game)) != GameHash)
            throw new IOException("This game executable differs from the tested Global build. Installation stopped. "
                + "Wait for a compatible build. You can still remove Censor Toggle here.");
    }

    internal static void RequireClosed()
    {
        foreach (string name in new [] { "SilverPalaceClient", Path.GetFileNameWithoutExtension(Game) })
        {
            Process[] matches = Process.GetProcessesByName(name);
            foreach (Process proc in matches) proc.Dispose();
            if (matches.Length != 0) throw new IOException("Close Silver Palace and try again. Setup never closes your game.");
        }
    }


    static string ReadConfig(string path)
    {
        if (new FileInfo(path).Length > 1024 * 1024)
            throw new IOException("Check the size of " + path);
        return File.ReadAllText(path, new UTF8Encoding(false, true));
    }

    internal static string EffectiveKey(string win)
    {
        var path = Safe(win, Key);
        if (!File.Exists(path)) return "F6";
        byte[] bytes = new byte[32];
        int n;
        using (var stream = File.OpenRead(path)) n = stream.Read(bytes, 0, bytes.Length);
        string value = Encoding.UTF8.GetString(bytes, 0, n).TrimStart('\uFEFF').Trim().ToUpperInvariant();
        return Regex.IsMatch(value, @"^F([1-69]|1[012])$") ? value : "F6";
    }

    static void CheckConflicts(string win)
    {
        const string camera = "Camera+ already has this switch. Use Home > Censor in Camera+ or remove Camera+ first.";
        foreach (var name in new [] { Mods + @"CenteredCamera\Scripts\main.lua", Mods + @"CenteredCamera\enabled.txt" })
            if (File.Exists(Safe(win, name))) throw new IOException(camera);
        if (File.Exists(Safe(win, Mods + @"CameraUnlock\enabled.txt")))
            throw new IOException("Disable CameraUnlock before installing Censor Toggle.");
        foreach (var path in new [] { "override.txt", "UE4SS.dll", "UE4SS-settings.ini", @"Mods\mods.txt" })
            if (File.Exists(Safe(win, path))) throw new IOException("Check the existing loader layout first. Found " + path);
        string mods = Safe(win, List);
        if (File.Exists(mods))
        {
            foreach (string line in ReadConfig(mods).Split('\n'))
            {
                string text = line.Split(';', '#')[0].Trim();
                var item = Regex.Match(text, @"^(CenteredCamera|CameraUnlock|FadeToggle)\s*:\s*(.*?)$", RegexOptions.IgnoreCase);
                if (!item.Success) continue;
                string name = item.Groups[1].Value.ToLowerInvariant();
                string value = item.Groups[2].Value;
                if (name == "fadetoggle" && value != "1") throw new IOException("FadeToggle is disabled in mods.txt. Review that entry before installing.");
                if (name == "centeredcamera" && value != "0") throw new IOException(camera);
                if (name == "cameraunlock" && value != "0") throw new IOException("Disable CameraUnlock in mods.txt first.");
            }
        }
        string ini = Safe(win, Settings);
        if (File.Exists(ini))
        {
            var required = new Dictionary<string,string>(StringComparer.OrdinalIgnoreCase) {
                { "ModsFolderPath", "" }, { "ControllingModsTxt", "" },
                { "HookEngineTick", "1" }, { "DefaultExecuteInGameThreadMethod", "EngineTick" },
                { "MajorVersion", "5" }, { "MinorVersion", "4" }
            };
            foreach (string line in ReadConfig(ini).Split('\n'))
            {
                string[] parts = line.Split(';', '#')[0].Split(new [] {'='}, 2);
                string expected;
                if (parts.Length == 2 && required.TryGetValue(parts[0].Trim(), out expected) &&
                    !String.Equals(expected, parts[1].Trim(), StringComparison.OrdinalIgnoreCase))
                    throw new IOException("Existing UE4SS setup differs. Check " + parts[0].Trim() + " in UE4SS-settings.ini.");
            }
        }
        Safe(win, Root + "Censor.txt");
    }

    internal sealed class Change
    {
        internal readonly string Name, Before, After;
        internal Change(string name, string before, string after) { Name = name; Before = before; After = after; }
    }

    internal static List<Change> Plan(string win, string source, bool remove)
    {
        var changes = new List<Change>();
        if (!remove) CheckConflicts(win);
        var names = remove ? new [] { Marker, Driver } : Payload.Keys.OrderBy(n => n == "dwmapi.dll").ToArray();
        foreach (string name in names)
        {
            string target = Safe(win, name);
            if (Directory.Exists(target)) throw new IOException("Expected a file at " + target);
            if (!remove)
            {
                string file = Safe(source, name);
                if (String.Equals(file, target, StringComparison.OrdinalIgnoreCase))
                    throw new IOException("Extract Setup outside the game folder.");
                if (!File.Exists(file) || Hash(file) != Payload[name])
                    throw new IOException("Missing or changed installer file. Extract the full ZIP again.\n" + name);
            }
            if (!File.Exists(target))
            {
                if (!remove) changes.Add(new Change(name, null, Payload[name]));
                continue;
            }
            if (name == Settings || name == List || name == Key) continue;
            string current = Hash(target);
            if (current == Payload[name])
            {
                if (remove) changes.Add(new Change(name, current, null));
            }
            else if (!remove && name == Driver && current == Previous)
                changes.Add(new Change(name, current, Payload[name]));
            else throw new IOException("This file belongs to a different version or was edited. Setup will leave it alone.\n" + name);
        }
        return changes;
    }

    // Only the exact v0.1.0 script can be replaced. Keep the prior bytes in
    // memory during the operation, including for a two-file removal.
    static void Put(string win, string name, byte[] bytes, string expected, string before)
    {
        string target = Safe(win, name);
        Directory.CreateDirectory(Path.GetDirectoryName(target));
        string part = Safe(win, name + "." + Guid.NewGuid().ToString("N") + ".tmp");
        bool created = false;
        try
        {
            using (var output = new FileStream(part, FileMode.CreateNew, FileAccess.Write, FileShare.None))
            {
                created = true;
                output.Write(bytes, 0, bytes.Length);
                output.Flush(true);
            }
            if (Hash(part) != expected) throw new IOException("Copy verification failed for " + name);
            target = Safe(win, name);
            if (before == null) File.Move(part, target);
            else
            {
                if (Hash(target) != before) throw new IOException("Changed during setup. Check " + name);
                File.Replace(part, target, null);
            }
            created = false;
        }
        finally { if (created) File.Delete(part); }
    }

    internal static void Apply(string win, string source, List<Change> changes)
    {
        var undo = new Stack<Action>();
        try
        {
            foreach (Change change in changes)
            {
                string target = Safe(win, change.Name);
                byte[] original = null;
                if (change.Before != null)
                {
                    if (Hash(target) != change.Before) throw new IOException("Changed during setup. Check " + change.Name);
                    original = File.ReadAllBytes(target);
                }
                if (change.After == null) File.Delete(target);
                else Put(win, change.Name, File.ReadAllBytes(Safe(source, change.Name)), change.After, change.Before);
                undo.Push(delegate {
                    if (original != null) Put(win, change.Name, original, change.Before, change.After);
                    else
                    {
                        string installed = Safe(win, change.Name);
                        if (Hash(installed) != change.After) throw new IOException("Check " + installed);
                        File.Delete(installed);
                    }
                });
                if (change.After == null ? File.Exists(target) : Hash(target) != change.After)
                    throw new IOException("Could not verify " + change.Name);
            }
        }
        catch (Exception problem)
        {
            var errors = new List<string>();
            while (undo.Count > 0)
                try { undo.Pop()(); } catch (Exception error) { errors.Add(error.Message); }
            string report = errors.Count == 0 ? "File changes were rolled back." :
                "Rollback incomplete. Keep the game closed and check these files.\n" + String.Join("\n", errors);
            throw new IOException(problem.Message + "\n" + report, problem);
        }
    }
}

internal sealed class Setup : Form
{
    readonly TextBox folder = new TextBox();
    readonly Label status;
    readonly string source = Path.Combine(AppDomain.CurrentDomain.BaseDirectory, "Files");
    static readonly Color Ink = Color.FromArgb(25, 46, 58), Teal = Color.FromArgb(10, 102, 98);

    Label Note(string copy, int x, int y, int width, int height, Color color, float size, bool bold = false)
    {
        var label = new Label {Text = copy, ForeColor = color, UseMnemonic = false,
            Font = new Font("Segoe UI", size, bold ? FontStyle.Bold : FontStyle.Regular)};
        label.SetBounds(x, y, width, height);
        Controls.Add(label);
        return label;
    }

    Button ActionButton(string copy, int x, int y, int width, EventHandler handler, bool main = false)
    {
        var button = new Button {Text = copy, FlatStyle = FlatStyle.Flat, Cursor = Cursors.Hand,
            BackColor = main ? Teal : Color.White, ForeColor = main ? Color.White : Ink};
        button.FlatAppearance.BorderColor = main ? Teal : Color.FromArgb(183, 199, 205);
        button.SetBounds(x, y, width, 38);
        button.Click += handler;
        Controls.Add(button);
        return button;
    }

    internal Setup()
    {
        Text = "Censor Toggle 0.1.1   |   Silver Palace Global";
        Font = new Font("Segoe UI", 10);
        BackColor = Color.White;
        AutoScaleDimensions = new SizeF(96, 96);
        AutoScaleMode = AutoScaleMode.Dpi;
        ClientSize = new Size(620, 414);
        FormBorderStyle = FormBorderStyle.FixedDialog;
        StartPosition = FormStartPosition.CenterScreen;
        MaximizeBox = false;
        Note("SILVER PALACE    /    WINDOWS x64", 25, 18, 445, 22, Teal, 9, true);
        Note("Censor Toggle", 22, 38, 435, 46, Ink, 21, true);
        Note("v0.1.1", 525, 46, 70, 28, Color.DimGray, 11);
        Note("Press F6 to switch close-up fading on or off. HUD Control keeps F7 and F8.",
             25, 89, 574, 28, Ink, 10);
        Note("Game folder", 25, 133, 550, 23, Ink, 10, true);
        folder.SetBounds(28, 166, 447, 28);
        folder.AccessibleName = "Game folder";
        Controls.Add(folder);
        ActionButton("Browse…", 486, 160, 108, Browse);
        Note("Includes UE4SS 4.0.0. If you have Camera+, use Home > Censor instead.",
             25, 211, 574, 38, Ink, 10);
        status = Note("", 27, 253, 564, 66, Teal, 10);
        ActionButton("Check", 28, 345, 115, delegate { Run("Check"); });
        ActionButton("Remove", 154, 345, 115, delegate { Run("Remove"); });
        ActionButton("Install / update", 391, 345, 201, delegate { Run("Install"); }, true);
        folder.TextChanged += delegate { SetStatus("Check the selected folder to see what Setup will install."); };
        SetStatus("Select your Silver Palace folder, then click Check.");
        foreach (var drive in DriveInfo.GetDrives())
        {
            if (drive.DriveType != DriveType.Fixed) continue;
            string guess = Path.Combine(drive.Name, @"SilverPalaceLauncherGlobal\Silver Palace");
            if (!File.Exists(Path.Combine(guess, @"SilverPalace\Binaries\Win64", ToggleFiles.Game))) continue;
            folder.Text = guess;
            break;
        }
    }

    void Browse(object sender, EventArgs args)
    {
        using (var picker = new FolderBrowserDialog { Description = "Select the Silver Palace folder", ShowNewFolderButton = false })
        {
            if (Directory.Exists(folder.Text)) picker.SelectedPath = folder.Text;
            if (picker.ShowDialog(this) == DialogResult.OK) folder.Text = picker.SelectedPath;
        }
    }

    void SetStatus(string copy, bool error = false)
    {
        status.ForeColor = error ? Color.FromArgb(150, 51, 35) : Teal;
        status.Text = copy;
    }

    void Run(string mode)
    {
        bool remove = mode == "Remove";
        try
        {
            string win = ToggleFiles.Resolve(folder.Text);
            if (!remove) ToggleFiles.VerifyGame(win);
            var changes = ToggleFiles.Plan(win, source, remove);
            string key = remove ? "" : ToggleFiles.EffectiveKey(win);
            if (changes.Count == 0)
            {
                SetStatus(remove ? "Censor Toggle is already removed." : "Censor Toggle is installed. Press " + key + " during gameplay.");
                return;
            }
            bool upgrade = changes.Any(item => item.Before == ToggleFiles.Previous);
            string summary = (upgrade ? "Update v0.1.0 to v0.1.1. " : "Install Censor Toggle v0.1.1. ") +
                "Your toggle key will be " + key + ". " +
                (changes.Any(item => item.Name.EndsWith(".dll")) ? "Includes missing UE4SS files." : "Reuses your UE4SS files.");
            if (mode == "Check") { SetStatus("Ready. " + summary); return; }
            ToggleFiles.RequireClosed();
            string prompt = remove ? "Remove Censor Toggle v0.1.1? Shared UE4SS files, your hotkey and the saved fade setting will stay in place." :
                summary + "\n\nLeave other fade mods disabled. Installing UE4SS can enable other mods in its folder. Unofficial mods can cause crashes or account penalties.";
            prompt += "\n\n" + win + "\n\n" + String.Join("\n", changes.Select(item => item.Name)) + "\n\nContinue?";
            if (MessageBox.Show(this, prompt, Text, MessageBoxButtons.YesNo, MessageBoxIcon.Warning, MessageBoxDefaultButton.Button2) != DialogResult.Yes) return;
            if (!remove) ToggleFiles.VerifyGame(win);
            var fresh = ToggleFiles.Plan(win, source, remove);
            if (!fresh.Select(c => c.Name + c.Before).SequenceEqual(changes.Select(c => c.Name + c.Before)) ||
                (!remove && key != ToggleFiles.EffectiveKey(win))) throw new IOException("Files changed. Check the game folder again.");
            ToggleFiles.RequireClosed();
            ToggleFiles.Apply(win, source, fresh);
            SetStatus(remove ? "Removed. Your preferences and shared UE4SS files are still in place." :
                "Installed. Start the game normally, then press " + key + " to toggle fading.");
        }
        catch (Exception error)
        {
            SetStatus(error.Message.Split('\n')[0], true);
            if (error.Message.Length > 130 || error.Message.Contains("\n"))
                MessageBox.Show(this, error.Message, Text, MessageBoxButtons.OK, MessageBoxIcon.Warning);
        }
    }

    [STAThread]
    static void Main()
    {
        Application.EnableVisualStyles();
        Application.SetCompatibleTextRenderingDefault(false);
        Application.Run(new Setup());
    }
}
