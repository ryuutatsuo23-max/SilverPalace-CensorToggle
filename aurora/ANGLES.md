# Silver Palace Censor Toggle v0.3.1 | Centered + Unlocked Angles

**This ZIP includes centering, wider tilt and the complete fade mod. Install it on its own.**

Keep your character, mount and nearby NPCs visible up close. Walking NPCs can pass through you without turning transparent. Scenery can still fade when it blocks your view.

## Choose one Aurora download

| v0.3.1 edition | What you get |
| --- | --- |
| [**Standard**](https://github.com/ryuutatsuo23-max/SilverPalace-CensorToggle/releases/download/v0.3.1/SilverPalace-CensorToggle-Aurora-v0.3.1.zip) | Keeps the game's camera settings, including the usual shoulder view and tilt limits. |
| [**Centered + Unlocked Angles**](https://github.com/ryuutatsuo23-max/SilverPalace-CensorToggle/releases/download/v0.3.1/SilverPalace-CensorToggle-Centered-Unlocked-Angles-Aurora-v0.3.1.zip) | Centers the character or rider during exploration and allows up to 89.9° of tilt in either direction on foot and mounted. You can still orbit freely. |

Both include the full fade mod and the **Observe mode fix**. Neither changes zoom or outfits. No UE4SS, menu or extra keys required. F6 stays free for Camera Mode.

## What's new in v0.3.1

- Both editions keep fade protection active in the game's normal Observe view on foot and mounted.
- The optional edition now keeps the character in the middle as you tilt up and return to level, even when switching between near and far zoom. Some indoor and battle angles are wider too. Obstacles can still limit the camera.
- Prefer the wider angles with the original shoulder framing? The [older Unlocked Angles build](https://github.com/ryuutatsuo23-max/SilverPalace-CensorToggle/releases/tag/v0.3.0) is still available. It predates the Observe fix.

**Known limitation** — A brief fade can still happen during combat or as a fight ends. Attacks may move the camera. Aiming, Camera Mode, dialogue and scripted scenes can temporarily pause the effect.

## Install or update

1. Close Silver Palace. Disable older versions, Solid Characters, Camera+ Survey and other mods that change fading or replace the same navigation script. Avoid combining camera overrides with the centered edition.
2. In Aurora's Silver Palace Mod Manager, choose **Add Mods → Install from Archive**. Select one release ZIP above and leave it zipped. The source archives are for developers.
3. Enable your chosen edition and launch through Aurora. Keep the PAK, UTOC and UCAS together for the centered edition.

To switch editions, close the game and disable the active one before enabling the other. To restore normal behavior, disable the mod and relaunch.

## Testing and support

The centered preview was tested on Silver Palace Global for Windows x64 with UE4SS disabled. Two characters and the mount stayed solid and centered in Observe. Aiming, dialogue, quest tracking and an Ultimate worked in that session. Both release packages passed 74 offline scenarios each. Standard was checked offline only. Other game versions may behave differently.

If you used the [legacy UE4SS edition](https://github.com/ryuutatsuo23-max/SilverPalace-CensorToggle/releases/tag/v0.1.1), disable FadeToggle first. Its installer leaves the shared loader in place. In testing, UE4SS itself interfered with Aurora mods. Check whether your other mods need it before changing it.

If startup or quest tracking breaks after an update, disable Censor Toggle and relaunch. To [report an issue](https://github.com/ryuutatsuo23-max/SilverPalace-CensorToggle/issues/new?template=fade.md), include the game version, edition, active mods and what you saw. Check the timestamps on `DragoHorse_CensorStatus.txt` and `DragoHorse_AnglesStatus.txt` under `SilverPalace/Saved`. Hide your UID and local paths before sharing.

Unofficial mod. Use at your own risk. Crashes or account penalties are possible.

## Credits and source

By **DragoHorse**. Thanks to **Murasaki** for [Solid Characters v2 and Free Camera Pitch](https://github.com/MurasakiYou/silver-palace-bureau/releases/tag/v1.0.0). Both ZIPs include the original navigation module and both MIT notices. Only the centered edition includes the adapted camera configuration files. The code licenses cover the respective mod code. Silver Palace and its assets belong to their owners.

[Release notes and checksums](https://github.com/ryuutatsuo23-max/SilverPalace-CensorToggle/releases/tag/v0.3.1) · [Build guide](https://github.com/ryuutatsuo23-max/SilverPalace-CensorToggle/tree/v0.3.1/aurora) · [MIT license](https://github.com/ryuutatsuo23-max/SilverPalace-CensorToggle/blob/v0.3.1/LICENSE)
