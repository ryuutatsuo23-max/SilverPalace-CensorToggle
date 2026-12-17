# Silver Palace Censor Toggle

**[Download v0.2.2 for Aurora](https://github.com/ryuutatsuo23-max/SilverPalace-CensorToggle/releases/download/v0.2.2/SilverPalace-CensorToggle-Aurora-v0.2.2.zip)** · [Release notes and checksum](https://github.com/ryuutatsuo23-max/SilverPalace-CensorToggle/releases/tag/v0.2.2) · [Report a problem](https://github.com/ryuutatsuo23-max/SilverPalace-CensorToggle/issues/new?template=fade.md)

Keep your character, nearby NPCs and your mount visible when the camera gets close. Walking pedestrians stay solid when you cross paths on foot or ride through them. Your camera position, zoom and outfits stay the same. Scenery can still fade when it blocks your view.

**Aurora is the switch.** This version is a single PAK. It needs no UE4SS, installer or extra hotkey. F6 stays available for Camera Mode.

| Censor Toggle in Aurora | After you launch the game |
| --- | --- |
| **Enabled** | Reduces close-up fading during exploration and riding. |
| **Disabled** | The game handles fading normally. |

## Install or update

1. Close Silver Palace. Disable any other copy of Censor Toggle, Solid Characters or another mod that overrides the navigation script or character fading. Use only one at a time.
2. In Aurora’s Silver Palace Mod Manager, choose **Add Mods → Install from Archive**. Select **SilverPalace-CensorToggle-Aurora-v0.2.2.zip** without extracting it. GitHub’s source archives are for developers.
3. Enable **Censor Toggle** and launch through Aurora. To restore normal fading, close the game, disable the entry and relaunch.

## Switching from UE4SS

Disable the old FadeToggle before enabling this version. The v0.1.1 installer’s **Remove** option leaves the shared UE4SS loader in place. In our tests, loading UE4SS by itself interfered with Aurora mods on this client. The tested setup used Aurora with UE4SS disabled. Check whether your other mods need that loader before changing it.

The Aurora version ignores your old hotkey and saved choice. If you use Camera+ for fading, choose either its **Home → Censor** control or this standalone mod. The [older UE4SS v0.1.1 release](https://github.com/ryuutatsuo23-max/SilverPalace-CensorToggle/releases/tag/v0.1.1) and [its installation guide](https://github.com/ryuutatsuo23-max/SilverPalace-CensorToggle/blob/v0.1.1/README.md) remain available.

## Compatibility and support

Tested on **Silver Palace Global 1.0.1.11, Windows x64**. Walking NPCs stayed solid on foot and from every mounted direction tested. Other versions, locations and character combinations may behave differently. Camera Mode, combat and some scripted views can temporarily pause the effect.

This mod shares a navigation script with Solid Characters. If quest tracking or startup breaks after an update, disable Censor Toggle and relaunch. When reporting an issue, include your game version, other mods, whether you were on foot or mounted, and what you saw. The last status is in `SilverPalace/Saved/DragoHorse_CensorStatus.txt`. Check its timestamp and hide your UID and local paths before sharing.

This is an unofficial mod. Updates can break compatibility. Use it at your own risk, including possible crashes or account penalties.

## Credits and source

By **DragoHorse**. Thanks to **Murasaki** for [Solid Characters v2](https://github.com/MurasakiYou/silver-palace-bureau/releases/tag/v1.0.0). The ZIP includes the unchanged navigation module, its original license and the license for Censor Toggle. Silver Palace and its assets belong to their owners.

[Source and build instructions](https://github.com/ryuutatsuo23-max/SilverPalace-CensorToggle/tree/v0.2.2/aurora) · [MIT license](https://github.com/ryuutatsuo23-max/SilverPalace-CensorToggle/blob/v0.2.2/LICENSE)
