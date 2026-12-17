# Censor Toggle + Unlocked Angles

Private Aurora test • 0.3.0 Preview 2 • Silver Palace Global for Windows

Enable this single mod in Aurora and launch the game. It combines the 0.2.2 close-up fade effect with camera configurations that allow up to 89.9° up or down. Use the normal camera controls. There is no menu, hotkey, saved angle setting or UE4SS dependency. Scenery and ground collision can still limit the view.

## Choose one edition

Close Silver Palace before changing editions. Enable just one navigation mod. Leave Camera+ Survey, Solid Characters, previous test builds, other camera unlocks and UE4SS off. Keep the matching PAK, UTOC and UCAS together in the same folder.

- To keep the game's original angles with reduced fading, disable this preview and enable Censor Toggle 0.2.2.
- To turn both changes off, disable both editions and restart the game.

## What to check

In open space tilt all the way up, then down. Hold each end for two seconds. Repeat on the mount. Walk or ride past a pedestrian, switch characters, and check quest tracking. Test Bentham if available. Try a combat camera and an indoor view. These configurations change some of those limits too.

The angle report in SilverPalace/Saved/DragoHorse_AnglesStatus.txt records the observed pitch range and the range held across four samples for each view. Brief extremes do not guarantee a usable camera angle. SilverPalace/Saved/DragoHorse_CensorStatus.txt reports the separate fade requests. A working fade script does not prove that the camera data loaded.

## Compatibility and credit

This build combines DragoHorse's Censor Toggle with Murasaki's Solid Characters v2 navigation module and the two unchanged Free Camera Pitch data files from [Silver Palace Bureau v1.0.0](https://github.com/MurasakiYou/silver-palace-bureau/releases/tag/v1.0.0). The camera marker and the Lua modules share one PAK. No Bureau application is included.

The upstream components targeted Global 1.0.1.8. The local test client is 1.0.1.11. If the game crashes or the camera, characters or quest tracking behave unexpectedly, close the game and disable the preview before relaunching. This is an unofficial private test. Game updates can break it.

Keep this archive local. The included MIT notices apply to the respective mod code. Game data belongs to its owners.
