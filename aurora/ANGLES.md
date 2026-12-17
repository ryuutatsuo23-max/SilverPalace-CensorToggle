# Censor Toggle + Camera Angles for Aurora

Private preview 0.3.0-preview1 for Silver Palace Global on Windows. The original Censor Toggle 0.2.2 remains the public fade-only release.

## Install

Close the game. In Aurora disable Camera+ Survey, the previous Censor Toggle, Solid Characters and any other navigation or fade override. Install the preview ZIP as a single mod. Enable only this package for those functions. Leave UE4SS off. HUD Control uses a separate widget script.

## Use

Fading works through Aurora as before. In normal exploration, press F9 to open the angle panel. Hold Alt to use the game's cursor. Alternatively use Up and Down to choose a row, Left and Right to adjust, then End to apply. Apply closes the panel. Close or F9 discards pending edits. Reset followed by Apply restores the game's angle settings.

- **Game default** leaves the camera limits alone. This is the first-launch setting.
- **Lower** requests up to 65 degrees looking up and leaves the overhead limit alone.
- **Custom** requests 35–89 degrees looking up and 60–89 degrees looking down.

A request only extends a narrower range. It never forces a view, zoom or camera position. The panel shows requested degrees. Obstacles and separate game limits can still restrict the result. If the game replaces a setting, the preview yields until a new view or selection. Camera Mode, combat, cinematic views and active menus can suspend the effect.

## First test

In open space tilt all the way up, then down. Hold each end for two seconds. Repeat with Lower and Custom at the same zoom, then try mounted. Confirm Reset returns to the original range. Check a walking pedestrian, HUD Control, Camera Mode and a tracked quest.

In SilverPalace/Saved the preview writes DragoHorse_CensorAngles.txt after Apply, DragoHorse_AnglesStatus.txt for settings and measured angle ranges, and DragoHorse_CensorStatus.txt for fading. A value that reads back does not guarantee a visible change. If a preference cannot be confirmed after saving, it may last only for this session.

If there is a problem, close the game, disable this entry and restore one previous navigation mod. Restart before testing. The preview is unofficial and has only undergone offline tests. Updates, crashes and account penalties are possible.

## Credit

DragoHorse's Censor Toggle uses Murasaki's unchanged Solid Characters v2 navigation module. Both MIT notices are included. Keep this test package local.
