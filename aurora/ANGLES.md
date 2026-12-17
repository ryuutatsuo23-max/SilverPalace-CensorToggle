# Censor Toggle + Unlocked Angles

Private Aurora test • 0.3.0 Preview 3 • Silver Palace Global for Windows

Enable this single mod in Aurora and launch the game. It keeps the Preview 2 exploration and mounted camera settings, with up to 89.9° of tilt in either direction. Preview 3 adds fade removal for steep player-controlled views during combat. Use the normal camera controls. There is no menu, hotkey, saved angle setting or UE4SS dependency. Scenery and ground collision can still limit the view.

Fade removal during a fight starts after a short steady tilt. Normal game fading can return at ordinary angles, while aiming, during special camera shots or if the mod cannot recognize the view. The mod checks how the camera behaves. It cannot identify an Ultimate or a line of dialogue by name.

## Choose one edition

Close Silver Palace before changing editions. Enable just one navigation mod. Leave Camera+ Survey, Solid Characters, previous test builds, other camera unlocks and UE4SS off. Keep the matching PAK, UTOC and UCAS together in the same folder.

- To keep the game's original angles with reduced fading, disable this preview and enable Censor Toggle 0.2.2.
- To return to Preview 2, close the game, disable Preview 3, remove its entry and import the saved Preview 2 ZIP. These builds use the same camera filenames.
- To turn both changes off, disable both editions and restart the game.

## What to check

1. In a fight, hold the lowest camera angle for two seconds, then try the opposite angle. Check that the character stays solid, including after a swap.
2. Aim and use an Ultimate. Check that the game controls each shot. Return to the steep view while the fight continues, then repeat after it ends.
3. Check dialogue or a cutscene, an indoor view, walking NPCs, the mount and a tracked quest. Check that the camera and fading recover after each transition.

The angle report in SilverPalace/Saved/DragoHorse_AnglesStatus.txt records the observed pitch range and the range held across four samples for each view. The combat row samples only while the mod requests protection. The report retains the number of activations, the last reason protection ended and the last steep tilt it skipped. SilverPalace/Saved/DragoHorse_CensorStatus.txt shows the current fade requests. Only an on-screen check can confirm the result.

## Compatibility and credit

This build combines DragoHorse's Censor Toggle with Murasaki's Solid Characters v2 navigation module and the two unchanged Free Camera Pitch data files from [Silver Palace Bureau v1.0.0](https://github.com/MurasakiYou/silver-palace-bureau/releases/tag/v1.0.0). The camera marker and the Lua modules share one PAK. No Bureau application is included.

The upstream components targeted Global 1.0.1.8. The local test client is 1.0.1.11. If the game crashes or the camera, characters or quest tracking behave unexpectedly, close the game and disable the preview before relaunching. This is an unofficial private test. Game updates can break it.

Keep this archive local. The included MIT notices apply to the respective mod code. Game data belongs to its owners.
