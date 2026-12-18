---
name: Report a visibility or compatibility problem
about: Help reproduce a problem in Silver Palace Censor Remover
title: "[Censor Remover] "
---

Please remove your UID, account details and local paths from screenshots and logs.

- Game version and region
- Censor Remover version and loader (Aurora or legacy UE4SS)
- Edition (Standard or Centered + Unlocked Angles)
- For Camera Mode, did you open F6 while moving or standing still? Did animations freeze?
- For indoor camera issues, which room and zoom level did you use?
- For an Observe issue, what happened on entry, while tilting and on exit?
- For a combat issue, which attack ended the fight and when did fading start or stop?
- Other active mods, including any that change fading or quest navigation
- On foot or mounted, and the direction you approached the NPC
- Does the issue persist after disabling Censor Remover and relaunching?

**Steps to reproduce**

**What you expected and what happened**

**Relevant status lines**

For Aurora, check the timestamp on `SilverPalace/Saved/DragoHorse_CensorStatus.txt`. Both v0.3.2 editions also write `DragoHorse_AnglesStatus.txt` there. For legacy UE4SS, include the hotkey, saved setting and relevant `[FadeToggle]` lines from `UE4SS.log`.
