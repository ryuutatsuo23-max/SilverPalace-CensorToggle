# Silver Palace Censor Toggle for Aurora

**0.2.2 local test by DragoHorse** · One Aurora PAK for close-up character and pedestrian visibility during exploration and riding. No separate app, UE4SS or HUD Control dependency.

**Use Aurora to switch the mod on or off.** Close the game, change the Censor Toggle switch in Aurora and relaunch. Enabled requests solid characters. Disabled returns control to the game. The mod no longer listens to F6 or reads the old saved preference. Camera Mode and HUD Control keep their own keys.

## Install

1. Close Silver Palace. In Aurora, switch off **Solid Characters (Aurora test)** and any other mod that changes the navigation script or controls character fading. Keep the old ZIP for rollback. Leave any older external helper closed.
2. For a fresh install, choose **Add Mods → Install from Archive** in Aurora's Silver Palace Mod Manager and select the entire Censor Toggle ZIP. Enable only one version of **Censor Toggle**. For an in-place update, keep the existing entry and skip importing a second copy. Leave HUD Control and skins as they were.
3. Launch through Aurora. Check that the quest marker follows you and the distance changes. If navigation or startup breaks, close the game and turn off Censor Toggle immediately.

## What changed

The previous build saw an empty HumanFlowActor list on a busy street. This version asks the current game instance for NPCFlowManager, using the same system lookup as the bundled navigation module. It requests full opacity on pedestrian contact and reduces the close-camera fade radius if the live NPCFlowConfig supports those changes.

Nearby NPCs are checked in four groups, one group per half second. The script checks up to 24 new positions per tick, tracks up to 24 nearby candidates and adjusts at most eight NPCs at once. It recognizes walking pedestrians by type or movement in the world. The mounted check also covers the front and back of the mount. A separate horse radius is used only if the active pedestrian configuration exposes it directly. Scene and quest settings are left alone.

Opening Camera Mode or entering combat temporarily releases the changes. They resume during normal exploration. Scenery can still fade. The mod does not change camera position, zoom, outfits or collision physics.

SilverPalace/Saved/DragoHorse_CensorStatus.txt records the latest test status. The foot and mount lines show the last settings found, how the mod recognized a walker and which changes were in effect nearby. Contact means the opacity ratio read back as 1. Mesh means at least one visible part had camera fading disabled. These readings cannot confirm opacity on screen. Check the timestamp when testing because disabling the mod leaves the last report in place.

## Test and rollback

With the Aurora entry enabled, let a pedestrian walk through your stationary character, then walk through one yourself. Ride past a pedestrian at the front, side and tail of the mount. Dismount and check another crossing. Try F6 for Camera Mode and Esc to exit. Check skins, quest navigation and HUD Control. For comparison, disable the Aurora entry before a separate launch.

To roll back, close Silver Palace, disable this preview and restore the previous Censor Toggle ZIP through Aurora. Only one mod can own the navigation script. To return to the game's original behavior, disable the Aurora entry and restart.

## Credits and compatibility

DragoHorse developed the Aurora integration, pedestrian tracking, reversible visibility changes and diagnostics. Thanks to Murasaki for [Silver Palace Bureau's Solid Characters v2](https://github.com/MurasakiYou/silver-palace-bureau/releases/tag/v1.0.0) and the navigation integration. The package imports its unchanged navigation module under a private name, replaces the fade tick and calls the original shutdown routine after cleanup. See LICENSE-Murasaki.txt for attribution and terms. Silver Palace and its assets belong to their owners.

The upstream component targeted Global 1.0.1.8. Earlier previews were tested on Global 1.0.1.11. This 0.2.2 preview needs in-game testing. Keep it local. No affiliation with the game developer or Aurora.

## Build from a source checkout

Use Python 3.12+, Lupa with Lua 5.4 and repak 0.2.3 for Windows. Run aurora/build.py with --repak pointing at the tool, --upstream pointing at the original Solid Characters v2 PAK from the v1.0.0 manual ZIP and --license pointing at Murasaki's original v1.0.0 LICENSE file. The builder checks all three hashes, runs the Lua tests before packaging and again on the final ZIP contents, and writes the verified archive under dist. It does not install anything.
