# Silver Palace Censor Toggle

Keep your character, your mount and nearby NPCs visible when the camera gets close. Walking NPCs can pass through you without turning transparent. Scenery can still fade when it blocks your view.

## Choose one Aurora download

| Edition | Camera angles |
| --- | --- |
| [**Standard v0.3.0**](https://github.com/ryuutatsuo23-max/SilverPalace-CensorToggle/releases/download/v0.3.0/SilverPalace-CensorToggle-Aurora-v0.3.0.zip) | Keeps the game's original camera limits. Choose this to update the original Censor Toggle. |
| [**Unlocked Angles v0.3.0**](https://github.com/ryuutatsuo23-max/SilverPalace-CensorToggle/releases/download/v0.3.0/SilverPalace-CensorToggle-Unlocked-Angles-Aurora-v0.3.0.zip) | Includes the same fade changes and allows up to 89.9° up or down on foot and mounted. Some indoor and battle angles also widen. |

**Install only one.** Both editions include the full fade mod. Aurora is the on/off switch. Neither edition needs UE4SS, a menu or hotkeys. F6 stays free for Camera Mode. Your zoom and outfits stay the same.

## What changed in v0.3.0

Both editions now reduce fading at steep, player-controlled combat angles and refresh visibility when exploration resumes. The game can still move the camera during attacks. The mod steps aside for detected aiming, cinematic shots and other special views.

**Known issue**

 Your character can briefly turn transparent when a fight ends, then become solid again. This also happened after a normal attack during testing. The effect can pause at ordinary combat angles, in Camera Mode and during scripted scenes. Ground collision and some camera presets may still limit tilt.

## Install or update

1. Close Silver Palace. Disable the previous version, Solid Characters, Camera+ Survey and any other mod that changes character fading or replaces the same navigation script. For Unlocked Angles, also disable any other camera pitch mod.
2. In Aurora’s Silver Palace Mod Manager, choose **Add Mods → Install from Archive**. Select one ZIP above without extracting it. The GitHub source archives are for developers.
3. Enable **Censor Toggle** or **Censor Toggle + Unlocked Angles**, then launch through Aurora. Keep the PAK, UTOC and UCAS together for Unlocked Angles.

To switch editions, close the game and disable the active edition before enabling the other. To restore normal fading, disable both and relaunch. The [previous v0.2.2 release](https://github.com/ryuutatsuo23-max/SilverPalace-CensorToggle/releases/tag/v0.2.2) remains available.

## Compatibility and support

The Aurora previews were tested on **Silver Palace Global 1.0.1.11, Windows x64** with UE4SS disabled. The angle preview reached both limits on foot and mounted. Walking NPCs stayed solid in exploration, and quest tracking worked in testing. Both v0.3.0 packages passed 61 offline scenarios each. Other builds and camera modes can behave differently.

If you used the [legacy UE4SS edition](https://github.com/ryuutatsuo23-max/SilverPalace-CensorToggle/releases/tag/v0.1.1), disable FadeToggle first. Its installer leaves the shared loader in place. In testing, UE4SS itself interfered with Aurora mods. Check whether your other mods need it before changing it.

If startup or quest tracking breaks after an update, disable Censor Toggle and relaunch. To [report an issue](https://github.com/ryuutatsuo23-max/SilverPalace-CensorToggle/issues/new?template=fade.md), include the game version, edition, active mods and what you saw. Check the timestamps on `DragoHorse_CensorStatus.txt` and `DragoHorse_AnglesStatus.txt` under `SilverPalace/Saved`. Hide your UID and local paths before sharing.

Unofficial mod. Use at your own risk. Updates can break compatibility. Crashes or account penalties are possible.

## Credits and source

By **DragoHorse**. Thanks to **Murasaki** for [Solid Characters v2 and Free Camera Pitch](https://github.com/MurasakiYou/silver-palace-bureau/releases/tag/v1.0.0). Both ZIPs include the original navigation module and both MIT notices. Only Unlocked Angles includes the camera configuration files. The code licenses cover the respective mod code. Silver Palace and its assets belong to their owners.

[Release notes and checksums](https://github.com/ryuutatsuo23-max/SilverPalace-CensorToggle/releases/tag/v0.3.0) · [Build guide](https://github.com/ryuutatsuo23-max/SilverPalace-CensorToggle/tree/v0.3.0/aurora) · [MIT license](https://github.com/ryuutatsuo23-max/SilverPalace-CensorToggle/blob/v0.3.0/LICENSE)
