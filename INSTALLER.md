# Building the standalone installer

This offline build targets Silver Palace Global 1.0.1.11 on Windows x64. The Lua and installer packages use the same three files under `FadeToggle`. The small ZIP needs a working UE4SS installation. The setup ZIP includes the runtime and a Windows Forms installer. Neither package includes Camera+, HUD Control, Aurora or a PAK.

## Build and test

Use Windows x64 with Python 3.10+, the .NET Framework 4.8 runtime and a .NET SDK with Roslyn. The local build used .NET SDK 10.0.300. Players only need the .NET Framework for Setup.

1. Get the [UE4SS 4.0.0 Windows runtime](https://github.com/UE4SS-RE/RE-UE4SS/releases/tag/v4.0.0). Place the unmodified `dwmapi.dll`, `UE4SS.dll` and UE4SS `LICENSE` together in a folder outside the checkout. The build verifies all three hashes. Do not copy these files into Git.
2. In the repository root, run the commands below. Set the runtime path to that folder.

```powershell
python -B pack.py
python -B installer/build.py --runtime ..\runtime
```

3. Find both ZIPs and matching SHA-256 files in `dist`. The build refuses to replace a different archive with the same name. The installer uses SHA-256 values in `installer/Setup.cs` to validate the payload and game. Intentional changes to those inputs require a new version and reviewed hashes.

For the upgrade and rollback tests, add `--upgrade-from dist\SilverPalace-CensorToggle-v0.1.0.zip` using the original portable ZIP. Add `--preview` for an offline rendering of the window, or `--check-game "D:\SilverPalaceLauncherGlobal\Silver Palace"` for an optional read-only check. The setup tests write only into a temporary directory under `dist`. They cover a clean folder, user preferences, conflict detection, damaged payloads, repair, removal and rollback. These tests do not launch the game or establish runtime compatibility.

## What Setup changes

- Setup checks the game build and install location. It rejects conflicting camera scripts, known incompatible settings, modified binaries, linked paths and unexpected versions of managed files. A clean installation includes UE4SS engine tick support. The Camera+ viewport tick stays disabled on a clean install.
- Setup adds missing files. It can replace the verified v0.1.0 Lua script. It preserves existing compatible settings, `mods.txt`, custom hotkeys and saved fade choices. An old F7 or F8 entry is left on disk and mapped to F6 at runtime. Both HUD Control shortcuts stay free with its default bindings.
- Setup lists the files for confirmation. It checks that the game is closed, verifies each copy and attempts to undo file changes if an operation fails. Empty directories can remain. Setup does not start Silver Palace or change Aurora.
- Remove checks the script and enable marker against this version, including after a game update. It leaves shared UE4SS files, preferences and unrelated mods installed. Removing the toggle alone does not return the game to an unmodded state.

The script and setup are unofficial. Compatibility and account safety cannot be guaranteed. A checksum identifies a particular file. A scan or test of another build does not cover it.
