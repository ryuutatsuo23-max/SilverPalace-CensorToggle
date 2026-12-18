# Silver Palace Censor Remover v0.3.2 | Centered + Unlocked Angles

**This ZIP includes centering, wider tilt, indoor zoom and the complete fade mod. Install it on its own.**

Keep your character, mount and nearby NPCs visible up close. Walking NPCs can pass through you without turning transparent. Scenery can still fade when it blocks your view.

## Choose one Aurora download

| v0.3.2 edition | What you get |
| --- | --- |
| [**Standard**](https://github.com/ryuutatsuo23-max/SilverPalace-CensorToggle/releases/download/v0.3.2/SilverPalace-CensorRemover-Aurora-v0.3.2.zip) | Keeps the game's camera settings, including the usual shoulder view and tilt limits. |
| [**Centered + Unlocked Angles**](https://github.com/ryuutatsuo23-max/SilverPalace-CensorToggle/releases/download/v0.3.2/SilverPalace-CensorRemover-Centered-Unlocked-Angles-Aurora-v0.3.2.zip) | Centers the character or rider during exploration and allows up to 89.9° of tilt in either direction on foot and mounted. Adds centered indoor zoom. You can still orbit freely. |

Both downloads include the complete visibility mod, including Observe. Choose **Standard** if you prefer the original camera. Neither edition changes outfits. Enable or disable the mod in Aurora with the game closed. No UE4SS, menu or hotkey is required.

## What's new in v0.3.2

- **Censor Toggle is now Censor Remover.** The repository address is unchanged. Disable your old copy before installing.
- **Both editions** keep nearby NPCs visible when you move the lens close in F6 Camera Mode. This covers the animated view when standing still and the frozen scene when you open it mid-stride. F6 and Esc are still the game's own controls.
- **Both editions** retain protection during Alt-Tab while the same gameplay camera stays active.
- **Centered + Unlocked Angles** keeps indoor exploration centered and lets you scroll in and out before entering Observe. The camera can still move closer near walls. Some indoor and battle angles are wider too.

**Known limits** — In a frozen scene, move the lens a little to help the mod detect Camera Mode. If the scene stops updating, press Esc, stand still and reopen F6. Scenery can still fade and tight rooms may limit the camera. Attacks may move the view and a brief fade is still possible during or after combat. Aiming, menus, dialogue and scripted scenes can temporarily pause protection.

## Install or update

1. Close Silver Palace. Disable older versions of Censor Toggle or Censor Remover, Solid Characters, Camera+ Survey and other mods that change fading or replace the same navigation script. Avoid combining camera overrides with the centered edition.
2. In Aurora's Silver Palace Mod Manager, choose **Add Mods → Install from Archive**. Select one release ZIP above and leave it zipped. The source archives are for developers.
3. Enable your chosen edition and launch through Aurora. Keep the PAK, UTOC and UCAS together for the centered edition.

To switch editions, close the game and disable the active one before enabling the other. To restore normal behavior, disable the mod and relaunch.

## Testing and support

The centered preview was tested on Silver Palace Global for Windows x64 with UE4SS disabled. Checks included both F6 entry modes at Pierre's Kitchen, indoor zoom and wall collision, dialogue, the world map, combat, an Ultimate, mounted play and Alt-Tab. Both editions passed 133 offline scenarios each. Standard was checked offline only. Other rooms and game versions may behave differently.

If you used the [legacy UE4SS edition](https://github.com/ryuutatsuo23-max/SilverPalace-CensorToggle/releases/tag/v0.1.1), disable FadeToggle first. Its installer leaves the shared loader in place. In testing, UE4SS itself interfered with Aurora mods. Check whether your other mods need it before changing it.

If startup or quest tracking breaks after an update, disable Censor Remover and relaunch. To [report an issue](https://github.com/ryuutatsuo23-max/SilverPalace-CensorToggle/issues/new?template=fade.md), include the game version, edition, active mods and what you saw. Check the timestamps on `DragoHorse_CensorStatus.txt` and `DragoHorse_AnglesStatus.txt` under `SilverPalace/Saved`. Hide your UID and local paths before sharing.

Unofficial mod. Use at your own risk. Crashes or account penalties are possible.

## Credits and source

By **DragoHorse**. Thanks to **Murasaki** for [Solid Characters v2 and Free Camera Pitch](https://github.com/MurasakiYou/silver-palace-bureau/releases/tag/v1.0.0). Both ZIPs include the original navigation module and both MIT notices. Only the centered edition includes the adapted camera configuration files. The code licenses cover the respective mod code. Silver Palace and its assets belong to their owners.

[Release notes and checksums](https://github.com/ryuutatsuo23-max/SilverPalace-CensorToggle/releases/tag/v0.3.2) · [Build guide](https://github.com/ryuutatsuo23-max/SilverPalace-CensorToggle/tree/v0.3.2/aurora) · [MIT license](https://github.com/ryuutatsuo23-max/SilverPalace-CensorToggle/blob/v0.3.2/LICENSE)
