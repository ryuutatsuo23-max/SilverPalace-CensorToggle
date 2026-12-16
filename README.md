# Silver Palace Censor Toggle

Press **F7** during gameplay to switch close-up camera fading on or off. This standalone version of the [Silver Palace Camera+](https://github.com/ryuutatsuo23-max/SilverPalace-CenteredCamera) Censor switch leaves your zoom and camera position alone.

**[Download v0.1.0 for Windows x64](https://github.com/ryuutatsuo23-max/SilverPalace-CensorToggle/releases/download/v0.1.0/SilverPalace-CensorToggle-v0.1.0.zip)** · [Release notes](https://github.com/ryuutatsuo23-max/SilverPalace-CensorToggle/releases/tag/v0.1.0) · [Report a problem](https://github.com/ryuutatsuo23-max/SilverPalace-CensorToggle/issues/new?template=fade.md)

| Setting | What you see |
| --- | --- |
| **Censor on** (default) | The game fades characters normally. |
| **Censor off** | Your character, nearby NPCs and your mount stay visible up close, including when pedestrians walk through you. |

Your choice saves automatically. Scenery can still fade when it blocks your view. This switch only controls camera fading. Outfits and game assets stay unchanged.

## Before installing

- Tested on **Silver Palace Global 1.0.1.11, Windows x64**, with a working **UE4SS 4.0.0** setup. The small Lua ZIP requires an existing loader. This unofficial mod can cause crashes or account penalties.
- **Already using Camera+?** Use **Home → Censor** there. The standalone script stops if it finds the standard CenteredCamera script or enable marker, even when its menu switch is off. Choose one version.
- Disable CameraUnlock and other fade plug-ins, including ASI versions. Leave HUD Control on **F8**.

## Install

1. Close Silver Palace. Download the release ZIP above and extract it outside the game folder.
2. Copy the entire **FadeToggle** folder into `SilverPalace\Binaries\Win64\ue4ss\Mods\` in your game installation. Check that the files look like this.

```text
ue4ss/
└── Mods/
    └── FadeToggle/
        ├── Scripts/
        │   └── main.lua
        ├── enabled.txt
        └── Hotkey.txt
```

3. Launch the game normally. Stand near an NPC, close menus and press **F7** once. Move the camera close, then press **F7** again to compare.

## Change the key or reset the setting

With the game closed, replace `F7` in `FadeToggle/Hotkey.txt` with a single function key from **F1** through **F12** except **F8**. An invalid or reserved key falls back to **F7**. To reset normal fading, delete only `FadeToggle/Censor.txt` while the game is closed. This file appears after the first successful save. It stores `1` for on and `0` for off.

To uninstall, close the game and move **FadeToggle** out of **Mods**. Keep the folder to preserve your choice.

## Troubleshooting

- The switch has no menu or pop-up. Search `ue4ss/UE4SS.log` for `[FadeToggle]` to see the key, current setting and save result. A “session only” entry means the setting could not be saved.
- The script pauses for recognized aiming, combat and cinematic views. Camera clipping, distance limits and hidden parts still apply.
- Unexpected game or loader file sizes stop the script. A size match cannot guarantee compatibility after an update. If it stops working, share your game and loader versions, the setting you used and the relevant FadeToggle log lines. Hide your UID and local paths.

## Source

The installed script is [FadeToggle/Scripts/main.lua](FadeToggle/Scripts/main.lua). Run `python pack.py` with Python 3.10+ to build the ZIP and SHA-256 file in `dist/`. The package contains only the three mod files above, this guide and the [MIT license](LICENSE).

By DragoHorse. Thanks to the [UE4SS team](https://github.com/UE4SS-RE/RE-UE4SS) and everyone who tested camera fading in Silver Palace.
