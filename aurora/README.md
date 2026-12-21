# Building Censor Remover for Aurora

See the [player guide](../README.md) for installation, compatibility and credits. All editions share the visibility driver. [Original Framing + Unlocked Angles](ORIGINAL-ANGLES.md) keeps the original pitch mod's offsets and zoom settings. [Centered + Unlocked Angles](ANGLES.md) also changes framing and indoor zoom.

## Build v0.3.3

Original Framing was added after the initial v0.3.3 release. Use this checkout to build all three editions. The [packaged Standard guide](STANDARD-v0.3.3.md) stays pinned to preserve the original ZIP while the repository documentation evolves.

Use Python 3.12 or later, Lupa with Lua 5.4 and repak 0.2.3 for Windows. Put the [original v0.2.2 ZIP](https://github.com/ryuutatsuo23-max/SilverPalace-CensorToggle/releases/download/v0.2.2/SilverPalace-CensorToggle-Aurora-v0.2.2.zip) in `dist/` or specify it with `--source`. For either angles build, install `blake3==1.0.12` and also place the original [v0.3.0 Unlocked Angles ZIP](https://github.com/ryuutatsuo23-max/SilverPalace-CensorToggle/releases/download/v0.3.0/SilverPalace-CensorToggle-Unlocked-Angles-Aurora-v0.3.0.zip) in `dist/`. Keep the original filenames. Inputs are checked by SHA-256 before use.

From the repository root, with repak in the current folder, run the command for your edition.

```powershell
python -B aurora/build_angles.py --repak .\repak.exe --standard
python -B aurora/build_angles.py --repak .\repak.exe --original-angles
python -B aurora/build_angles.py --repak .\repak.exe --centered
```

Add `--check` to verify without retaining output. Each build runs 30 base, 31 angle, 13 Observe, 59 Camera Mode and cursor scenarios and 74 additional regression cases against the composed script and the reopened package. Standard rejects extra PAK entries and camera containers. Original Framing checks 237 shots and both camera files against the pinned pitch release. Builds run offline and write the ZIP and checksum under `dist/`. They leave the game installation alone.

## Reproduce the original v0.2.2 package

Use Python 3.12 or later with Lupa’s Lua 5.4 runtime and repak 0.2.3 for Windows. From the repository root, run `python -B aurora/build.py --help` for the required paths.

- `--repak` points to the repak executable.
- `--upstream` points to Murasaki’s original Solid Characters v2 PAK from the [Silver Palace Bureau v1.0.0 manual release](https://github.com/MurasakiYou/silver-palace-bureau/releases/tag/v1.0.0).
- `--license` points to the original LICENSE file from that release.

The builder verifies the SHA-256 of each input, checks the navigation dependency and runs the isolated Lua scenarios. It reopens the ZIP and PAK, compares both modules with the tested inputs, then runs the same scenarios on the packaged code. It writes the ZIP and a SHA-256 file under `dist/`. It leaves the game installation alone.

The [original guide](STANDARD.md) stays pinned so the v0.2.2 package remains reproducible.

## Visibility in all editions

[PhotoFade.lua](PhotoFade.lua) adds Camera Mode and background handling to the hash-checked v0.3.1 driver. Protection can carry over for up to 0.50 seconds during UI entry and another 0.45 seconds while the lens settles. Dialogue and cinematic signals cancel the wait. A cursor alone cannot activate protection. When photography freezes player motion, the driver checks for a photo screen or camera signal, or for independent lens movement while the player stays still. It tracks NPC proximity to the lens and skips character contact changes. The game controls pausing and camera movement.

While the F6 lens is still, a walking freeze may retain existing coverage for a verified nearby NPC. The hold requires walking history, matching ownership, stable camera and player positions, and continuing proximity. It hands off to the normal photo detector when the lens moves. The `frozen close` field counts these holds. Animated F6 can revalidate a detached lens after a short gap. `photo interruptions` counts interruptions and recoveries. [FightReadout.lua](FightReadout.lua) records steep combat angles without changing the combat thresholds.

Observe has a separate path for the local player in the normal world state. It checks ownership, timing, aim, look controls, view target and lens before requesting visibility. It skips crowd work and pauses during a combat handoff. The status report separates Observe samples from normal exploration.

The builder composes [ObserveFade.lua](ObserveFade.lua) and [CombatFade.lua](CombatFade.lua) into the verified v0.2.2 driver. The fight path only uses the existing camera dither request and cleanup. It skips pedestrian scans and mesh edits. Exploration still runs the original fade logic. The shared camera flag may affect other objects that use that same flag.

Combat requires the local player, `EWS_Fight`, a pawn or camera proxy, the observed 78–82° field of view window and matching steep control and view pitches for 80 ms. The trigger starts at 36° and releases below 28° to prevent repeated changes near the boundary. The checks reject known aim, alternate framing, observed or cinematic cameras, cursor screens and other world states. The camera must settle again after a handoff. This heuristic can miss unusual battle views or misclassify a scripted shot matching all the same conditions. The extra log fields record the decision without collecting quest details or world coordinates.

An already protected fight view can continue for up to 0.6 seconds as the camera moves toward its walking shoulder preset. The driver checks the same player and camera, matching tilt, input lock, expected framing and a 78–91° field of view. A cut or unknown world state releases the request. When normal play resumes for the same player within six seconds, the driver refreshes protection immediately and up to five more times over 0.4 seconds. It skips missed intervals and resumes its usual 0.25-second cadence. The angle report retains this return even if it falls between log writes. A brief fade was still visible during one tested exit with all six requests. The status shows requests, not rendered opacity.

Standard uses the same thresholds. At a +35° cap, a fresh 36° combat trigger cannot start in that direction. Refreshing visibility on return to exploration does not require the steep combat trigger.

## Centered + Unlocked Angles only

The [upstream pitch changes](https://github.com/MurasakiYou/silver-palace-bureau/blob/d27cc7eb50c03ff23c0757149b3181cecebc805d/builder/camera_unlock.py) are already in the pinned v0.3.0 camera files. [camera_presets.py](camera_presets.py) centers known exploration shots and updates the matching chunk hashes. [test_camera_presets.py](test_camera_presets.py) checks the targeted offsets, unchanged data and integrity of the resulting containers. The original marker and both Lua modules share a single PAK. The angle observer only measures the view.

The indoor pass accepts only the verified centered containers. It enables the Interior zoom group at 120, 150 and 180 units and preserves the full indoor collision probe across the three shots. The verifier reconstructs the allowed edits for 23 indoor presets and their chunk hashes. Run `python -B aurora/test_camera_presets.py` to include negative tests for unknown and already edited inputs.

The included MIT notices apply to their respective code. All game content belongs to its owners.

## Runtime behavior

Aurora loads the script at startup. There is no input listener or saved preference. The mod imports Murasaki’s unchanged navigation module under a private name, replaces the fade tick and calls the original shutdown routine after cleanup. The upstream module targeted Global 1.0.1.8. Retest navigation after client updates.

The mod looks up NPCFlowManager through the active game instance. It requests full opacity on pedestrian contact, reduces the close-camera fade radius and adjusts an exposed horse fade radius while mounted. Each field is restored independently when the mod releases the camera, provided the value still belongs to the mod.

The fallback checks four NPC classes, one group per half second. It samples up to 24 new positions per tick, tracks up to 24 nearby candidates and adjusts at most eight NPCs at once. The mounted check also covers the front and back of the mount. It leaves scenery and collision physics alone.

## Reading the status file

For Camera Mode, compare `photo starts`, `photo handoffs`, `frozen check` and `photo coverage` with what you see on screen. For Alt-Tab check `cursor holds` and `cursor state`. A request records the mod's decision and cannot confirm the rendered result.

The foot and mount flow lines record the last settings available for each view. In the Global 1.0.1.11 test, the game exposed the shared settings even though the individual walker list was empty. Walking NPCs stayed solid on screen. An empty crossing entry alone does not establish a failure.

Check a pedestrian walking past a standing player, walk through a moving NPC, then ride past one head-on, sideways and from behind. Dismount, check tracking distance, enter and leave Camera Mode, then compare with a separate launch with the mod disabled.
