# Silver Palace Censor Remover

Keep your character, mount and nearby NPCs visible up close. Walking NPCs can pass through you without turning transparent. Scenery can still fade when it blocks your view.

## Choose one Aurora download

| v0.3.3 edition | What you get |
| --- | --- |
| [**Standard**](https://github.com/ryuutatsuo23-max/SilverPalace-CensorToggle/releases/download/v0.3.3/SilverPalace-CensorRemover-Aurora-v0.3.3.zip) | Keeps the game's camera settings, including the usual shoulder view and tilt limits. |
| [**Original Framing + Unlocked Angles**](https://github.com/ryuutatsuo23-max/SilverPalace-CensorToggle/releases/download/v0.3.3/SilverPalace-CensorRemover-Original-Framing-Unlocked-Angles-Aurora-v0.3.3.zip) | Keeps the usual off-center framing and the game's own zoom. Look up or down by up to 89.9° on foot and on horseback. Indoor distance stays fixed where the game sets it. |
| [**Centered + Unlocked Angles**](https://github.com/ryuutatsuo23-max/SilverPalace-CensorToggle/releases/download/v0.3.3/SilverPalace-CensorRemover-Centered-Unlocked-Angles-Aurora-v0.3.3.zip) | Centers the character or rider during exploration and allows up to 89.9° of tilt in either direction on foot and mounted. Adds centered indoor zoom. You can still orbit freely. |

Each ZIP includes the complete visibility mod, including Observe. Outfits stay the same. Enable or disable the mod in Aurora with the game closed. No UE4SS, menu or hotkey is required.

## What's new in v0.3.3

- **F6 while walking** can now keep a nearby NPC solid when the scene freezes with the lens already close. You can leave the camera still. This applies when the mod was already protecting that NPC in gameplay.
- **Animated F6** can recover after a short interruption once the mod confirms the same photo camera again.

Want adjustable zoom, shoulder view or experimental first person? [Camera+ for Aurora](https://github.com/ryuutatsuo23-max/SilverPalace-CenteredCamera/releases/tag/v6.18.0) includes these fixes and the full visibility mod. **Use it on its own.** First person is experimental and a work in progress.

**Known limits** — An NPC outside the initial protected group may still need a small camera movement. If the scene stops updating, press Esc, stand still and reopen F6. Scenery can still fade and tight rooms may limit the camera. Brief fading is possible during or after combat, especially when looking straight up between attacks. Aiming, menus, dialogue and scripted scenes can pause protection.

## Install or update

1. Close Silver Palace. Disable older versions of Censor Toggle or Censor Remover, Solid Characters, Camera+ (including test builds) and other mods that change fading or replace the same navigation script. Use only one camera mod with either unlocked angles edition.
2. In Aurora's Silver Palace Mod Manager, choose **Add Mods → Install from Archive**. Select one release ZIP above and leave it zipped. The source archives are for developers.
3. Enable your chosen edition and launch through Aurora. Keep the PAK, UTOC and UCAS together for either unlocked angles edition.

To switch editions, close the game and disable the active one before enabling the other. To restore normal behavior, disable the mod and relaunch.

## Testing and support

The shared F6 change was playtested in Camera+ on Silver Palace Global for Windows x64 with UE4SS disabled. A nearby NPC remained solid on frozen openings both indoors and outdoors with the lens still. Each of the three v0.3.3 packages passed 207 offline scenarios. Original Framing also passed 16 in-game checks, including nearby NPCs in F6, tilt on foot and on horseback, normal outdoor zoom and fixed indoor distance in the tested shop. Standard and Centered were checked offline.

If you used the [legacy UE4SS edition](https://github.com/ryuutatsuo23-max/SilverPalace-CensorToggle/releases/tag/v0.1.1), disable FadeToggle first. Its installer leaves the shared loader in place. In testing, UE4SS itself interfered with Aurora mods. Check whether your other mods need it before changing it.

If startup or quest tracking breaks after an update, disable Censor Remover and relaunch. To [report an issue](https://github.com/ryuutatsuo23-max/SilverPalace-CensorToggle/issues/new?template=fade.md), include the game version, edition, active mods and what you saw. Check the timestamps on `DragoHorse_CensorStatus.txt` and `DragoHorse_AnglesStatus.txt` under `SilverPalace/Saved`. Hide your UID and local paths before sharing.

Unofficial mod. Use at your own risk. Crashes or account penalties are possible.

## Credits and source

By **DragoHorse**. Thanks to **Murasaki** for [Solid Characters v2 and Free Camera Pitch](https://github.com/MurasakiYou/silver-palace-bureau/releases/tag/v1.0.0). All three ZIPs include the original navigation module and both MIT notices. The two unlocked angles editions also include camera configuration files. The code licenses cover the respective mod code. Silver Palace and its assets belong to their owners.

[Release notes and checksums](https://github.com/ryuutatsuo23-max/SilverPalace-CensorToggle/releases/tag/v0.3.3) · [Build guide](https://github.com/ryuutatsuo23-max/SilverPalace-CensorToggle/tree/main/aurora) · [MIT license](https://github.com/ryuutatsuo23-max/SilverPalace-CensorToggle/blob/v0.3.3/LICENSE)
