# Silver Palace Censor Toggle

Press **F6** during gameplay to switch close-up camera fading on or off. This standalone version of the [Silver Palace Camera+](https://github.com/ryuutatsuo23-max/SilverPalace-CenteredCamera) Censor switch leaves your zoom and camera position alone.

**[Download v0.1.1 with UE4SS](https://github.com/ryuutatsuo23-max/SilverPalace-CensorToggle/releases/download/v0.1.1/SilverPalace-CensorToggle-v0.1.1-Install.zip)** · [Small Lua ZIP](https://github.com/ryuutatsuo23-max/SilverPalace-CensorToggle/releases/download/v0.1.1/SilverPalace-CensorToggle-v0.1.1.zip) · [Release notes and checksums](https://github.com/ryuutatsuo23-max/SilverPalace-CensorToggle/releases/tag/v0.1.1) · [Report a problem](https://github.com/ryuutatsuo23-max/SilverPalace-CensorToggle/issues/new?template=fade.md)

Choose the installer for automatic setup. Choose the small ZIP if you already have UE4SS 4.0.0 and prefer to copy the files yourself. Both downloads include the same F6 toggle.

HUD Control v1.0 uses **F7** to hide the HUD and **F8** to open its menu. This version reserves both keys. A saved F7 or F8 now uses F6, even if the old key still appears in the file. Existing custom keys outside that pair still work. For an older v0.1.0 download, change its hotkey file to F6 before playing with HUD Control.

| Setting | What you see |
| --- | --- |
| **Censor on** (default) | The game fades characters normally. |
| **Censor off** | Your character, nearby NPCs and your mount stay visible up close, including when pedestrians walk through you. |

Your choice saves automatically. Scenery can still fade when it blocks your view. This switch only controls camera fading. Outfits and game assets stay unchanged.

## Before installing

- The original v0.1.0 toggle was tested in **Silver Palace Global 1.0.1.11, Windows x64** with **UE4SS 4.0.0**. The v0.1.1 installer and hotkey changes passed offline checks. Joint gameplay with HUD Control still needs confirmation. This unofficial mod can cause crashes or account penalties.
- **Already using Camera+?** Use **Home → Censor** there. The standalone script stops if it finds the standard CenteredCamera script or enable marker, even when its menu switch is off. Choose one version.
- Disable CameraUnlock and other fade plug-ins, including ASI versions. Check any custom HUD Control bindings before using F6.

## Easy install with UE4SS included

1. Close Silver Palace. Extract the entire **SilverPalace-CensorToggle-v0.1.1-Install.zip** outside the game folder.
2. Run **Setup.exe** beside its **Files** folder. Confirm the detected game folder or use **Browse**.
3. Click **Check**, then **Install / update**. Review the files and confirm. Setup keeps existing compatible settings, your custom key and your saved fade choice.
4. Launch normally. Press **F6** during gameplay to compare the two settings. If you have a custom binding, use the key shown by Setup.

To uninstall, close the game and use **Remove**. It leaves shared UE4SS files, other mods and your preferences installed. Choose one installation method.

## Install the small Lua ZIP with an existing UE4SS setup

1. Close Silver Palace. Extract the small Lua ZIP outside the game folder.
2. For an upgrade, back up your existing FadeToggle folder outside Mods and keep your Censor.txt and custom Hotkey.txt. Copy the entire **FadeToggle** folder into `SilverPalace\Binaries\Win64\ue4ss\Mods\` in your game installation. Check that the files look like this.

```text
ue4ss/
└── Mods/
    └── FadeToggle/
        ├── Scripts/
        │   └── main.lua
        ├── enabled.txt
        └── Hotkey.txt
```

3. Launch the game normally. Stand near an NPC, close menus and press **F6** once. Move the camera close, then press **F6** again to compare.

## Change the key or reset the setting

With the game closed, replace `F6` in `FadeToggle/Hotkey.txt` with a single function key from **F1** through **F12** except **F7** and **F8**. An invalid or reserved key falls back to **F6**. To reset normal fading, delete only `FadeToggle/Censor.txt` while the game is closed. This file appears after the first successful save. It stores `1` for on and `0` for off.

For a manual install, close the game and move **FadeToggle** out of **Mods**. Keep the folder to preserve your choice.

## Troubleshooting

- The switch has no menu or pop-up. Search `ue4ss/UE4SS.log` for `[FadeToggle]` to see the key, current setting and save result. A “session only” entry means the setting could not be saved.
- The script pauses for recognized aiming, combat and cinematic views. Camera clipping, distance limits and hidden parts still apply.
- Unexpected game or loader file sizes stop the script. A size match cannot guarantee compatibility after an update. If it stops working, share your game and loader versions, the setting you used and the relevant FadeToggle log lines. Hide your UID and local paths.

## Source

See [installer build and verification](INSTALLER.md) for the setup ZIP. The installed script is [FadeToggle/Scripts/main.lua](FadeToggle/Scripts/main.lua). Run `python pack.py` with Python 3.10+ to build the small ZIP and SHA-256 file in `dist/`. The package contains only the three mod files above, this guide and the [MIT license](LICENSE).

By DragoHorse. Thanks to the [UE4SS team](https://github.com/UE4SS-RE/RE-UE4SS) and everyone who tested camera fading in Silver Palace.
