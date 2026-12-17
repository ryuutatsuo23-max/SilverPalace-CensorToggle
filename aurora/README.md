# Silver Palace Censor Toggle for Aurora

**0.2.1 local test by DragoHorse** · One Aurora PAK for close-up character and pedestrian visibility during exploration and riding. No separate app, UE4SS or HUD Control dependency.

This preview tracks approaching walkers before they reach the player. It checks the space between the player and camera, and requests full pedestrian opacity on contact both on foot and mounted when the game exposes the setting. The script can recognize a rider from the character attached to the controlled mount when camera data is missing.

## Install

1. Close Silver Palace. In Aurora, switch off **Solid Characters (Aurora test)** and any other mod that changes the navigation script or controls character fading. Keep the old ZIP for rollback. Leave the external F6 helper closed.
2. For a fresh install, choose **Add Mods → Install from Archive** in Aurora's Silver Palace Mod Manager and select the entire Censor Toggle ZIP. Enable only one version of **Censor Toggle**. For an in-place update, keep the existing entry and skip importing a second copy. Leave HUD Control and skins as they were.
3. Launch through Aurora. Check that the quest marker follows you and the distance changes. If navigation or startup breaks, close the game and turn off Censor Toggle immediately.

## Controls

| Action | Expected result |
|---|---|
| Enable in Aurora and start a fresh test | Censor off. Close-up characters should stay solid. |
| Press F6 in normal gameplay | Censor on. The game controls fading again. |
| Press F6 again | Censor off. Request solid characters again. |
| Open a menu, enter combat or use Observe | Temporarily release the changes. |
| Disable the Aurora entry and restart | Remove the complete script override, including its navigation component. |

F6 is a temporary test key shared with the game's Camera Mode. It can activate both. The script leaves the game's keys alone. F7 and F8 remain available to HUD Control. Scenery can still fade. This mod does not change skins, camera positions or zoom.

The switch tries to save your choice in SilverPalace/Saved/DragoHorse_CensorToggle.txt. A value of 1 enables normal fading. A value of 0 requests solid characters. An update reuses the saved setting.

Check SilverPalace/Saved/DragoHorse_CensorStatus.txt for the version, current view and detection method. While solid mode is active, the script remembers the last nearby walker overlap for each view during this session. The foot crossing and mount crossing lines survive dismounting, pausing and switching back to normal fading. Contact means the opacity setting was at full strength. Mesh means at least one visible NPC part had camera fading disabled. These checks report proximity and settings. Confirm the result on screen.

## Test and rollback

With Censor off, let a pedestrian walk through your stationary character, then walk through one yourself. Ride through a walker and dismount. Compare with Censor on. Check skin appearance, quest navigation and HUD Control, then restart to confirm the saved choice. The walking NPC controls depend on the interfaces exposed by this client. A missing interface can leave those NPCs fading.

To roll back, close Silver Palace, disable this preview and restore the previous Censor Toggle ZIP through Aurora. Only one mod can own the navigation script. To return to the game's original behavior, disable the Aurora entry and restart.

## Credits and compatibility

DragoHorse developed the Aurora controls, saved preferences, reversible pedestrian and mesh changes, and diagnostics. Thanks to Murasaki for [Silver Palace Bureau's Solid Characters v2](https://github.com/MurasakiYou/silver-palace-bureau/releases/tag/v1.0.0) and the navigation integration. The package imports its unchanged navigation module under a private name, replaces the fade tick and calls the original shutdown routine after cleanup. See LICENSE-Murasaki.txt for attribution and terms. Silver Palace and its assets belong to their owners.

The upstream component targeted Global 1.0.1.8. The 0.2.0 preview passed a limited in-game check on Global 1.0.1.11 for the player, mount, stationary NPCs, HUD Control, skins and quest tracking. Walking NPCs still faded. This 0.2.1 preview needs in-game testing. Keep it local. No affiliation with the game developer or Aurora.

## Build from a source checkout

Use Python 3.12+, Lupa with Lua 5.4 and repak 0.2.3 for Windows. Run aurora/build.py with --repak pointing at the tool, --upstream pointing at the original Solid Characters v2 PAK from the v1.0.0 manual ZIP and --license pointing at Murasaki's original v1.0.0 LICENSE file. The builder checks all three hashes, runs the Lua tests before packaging and again on the final ZIP contents, and writes the verified archive under dist. It does not install anything.
