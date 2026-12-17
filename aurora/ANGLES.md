# Censor Toggle + Unlocked Angles v0.3.0

This ZIP includes the complete fade mod and the wider camera limits. Use Aurora to turn it on or off. There are no hotkeys, menus or UE4SS requirements.

1. Close Silver Palace. Disable older versions, Standard, Solid Characters, Camera+ Survey, other camera unlocks and mods that replace the same navigation script.
2. In Aurora’s Silver Palace Mod Manager choose **Add Mods → Install from Archive** and select `SilverPalace-CensorToggle-Unlocked-Angles-Aurora-v0.3.0.zip`. Keep the PAK, UTOC and UCAS together.
3. Enable **Censor Toggle + Unlocked Angles** and launch through Aurora. Use your normal camera controls. To remove the effect, close the game, disable this entry and relaunch.

Prefer the original camera limits? Disable this edition before switching to [Standard v0.3.0](https://github.com/ryuutatsuo23-max/SilverPalace-CensorToggle/releases/download/v0.3.0/SilverPalace-CensorToggle-Aurora-v0.3.0.zip). Both editions include the same fade changes.

## What to expect

Your character, nearby pedestrians and mount stay visible up close during exploration. Scenery can still fade. Tilt can reach 89.9° up and down on foot and mounted. Some indoor and battle camera presets also change. Ground collision can still limit the view. Attacks can still move the camera.

At steep combat angles, fade removal starts once the camera settles. It pauses for detected special shots, aiming and some game-controlled views. **Your character may briefly fade after combat before visibility recovers.** This happened after a normal attack during testing.

Tested in the Aurora previews on **Silver Palace Global 1.0.1.11 for Windows x64** with UE4SS disabled. The original components targeted Global 1.0.1.8. If camera movement, startup or quest tracking breaks, disable this mod and relaunch. This is an unofficial mod. Updates can break it. Use at your own risk, including possible crashes or account penalties.

[Report an issue](https://github.com/ryuutatsuo23-max/SilverPalace-CensorToggle/issues/new?template=fade.md) with the game version, active mods and what you saw. The local status files are `SilverPalace/Saved/DragoHorse_CensorStatus.txt` and `SilverPalace/Saved/DragoHorse_AnglesStatus.txt`. Hide your UID and local paths before sharing.

## Credits

**DragoHorse** made Censor Toggle. Thanks to **Murasaki** for the unchanged Solid Characters v2 navigation module and Free Camera Pitch configuration files from [Silver Palace Bureau v1.0.0](https://github.com/MurasakiYou/silver-palace-bureau/releases/tag/v1.0.0). The Bureau application is not required. Both MIT notices apply to their respective mod code. Silver Palace and its game content belong to their owners.
