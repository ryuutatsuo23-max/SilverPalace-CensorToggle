-- Private angle build only. The builder places this beside the original
-- fade tick so both modes share ownership, shutdown and error cleanup.
local combat = {gate="waiting", last="unseen", cut="none", starts=0, blocked="none"}
local fightPC, fightPawn, fightView, fightManager, fightCam, fightWorld
local since, sign

local function readPitch(rot)
    local v = field(rot, "Pitch")
    if type(v) ~= "number" or v ~= v or math.abs(v) > 720 then return end
    local degrees = (v + 180) % 360 - 180
    if math.abs(degrees) <= 90.01 then return degrees end
end

local function resetFight(why)
    if combat.gate == "protected" then combat.cut = why end
    combat.gate = why
    if since then
        since, sign, fightPC, fightPawn, fightView, fightManager, fightCam, fightWorld = nil
    end
end

-- A steep view can be pushed very close by the ground. A minimum camera
-- distance would reject exactly that view. Require matching player tilt
-- and the ordinary fight lens instead. Never infer combat from pitch/FOV.
local function checkFight(w, pc, current, cam, dt)
    combat.input, combat.lens, combat.pitch = nil, nil, nil
    if not (dt > 0 and dt <= 0.25) then return "timing gap" end
    local input = readPitch(call(pc, "GetControlRotation"))
    if not input then return "no control pitch" end
    local active = combat.gate == "protected"
    local limit = active and 28 or 36
    if math.abs(input) < limit then return "ordinary tilt" end
    combat.input = input
    local mgr = field(pc, "PlayerCameraManager")
    local view = call(pc, "GetViewTarget")
    if call(mgr, "IsValid") ~= true or call(view, "IsValid") ~= true then return "no view" end
    if view ~= current and (view ~= fightView or current ~= fightPawn) and
       className(view) ~= "SPCameraManagerProxyActor" then
        return "other view"
    end
    if field(current, "IsAiming") and call(current, "IsAiming") ~= false then return "aim" end
    local fov = call(mgr, "GetFOVAngle")
    if type(fov) == "number" and fov > 0 and fov < 180 then combat.lens = fov end
    if type(fov) ~= "number" or not (fov >= 78 and fov <= 82) then return "special lens" end
    local pitch = readPitch(call(mgr, "GetCameraRotation"))
    combat.pitch = pitch
    if not pitch or math.abs(pitch) < limit or math.abs(pitch - input) > (active and 12 or 6) then
        return "view diverged"
    end
    -- If the camera rig is readable, exclude shoulder aim and alternate
    -- presets even when the field of view briefly crosses 80 degrees.
    local bone = field(field(cam, "CoreModule"), "OriginCameraBoneInfo")
    local offset = field(bone, "SocketOffset")
    local y, z = field(offset, "Y"), field(offset, "Z")
    if type(y) == "number" and type(z) == "number" and
       not (math.abs(y) <= 3 and z >= 34 and z <= 46) then return "other framing" end
    local direction = input < 0 and -1 or 1
    if w ~= fightWorld or pc ~= fightPC or current ~= fightPawn or cam ~= fightCam or
       view ~= fightView or mgr ~= fightManager or direction ~= sign then
        if active then combat.cut = "camera handoff" end
        fightWorld, fightPC, fightPawn, fightCam = w, pc, current, cam
        fightView, fightManager, since, sign = view, mgr, elapsed, direction
    end
    -- Recheck every tick and drop immediately on a cut. A returning lens
    -- must settle again, even if a different character owns the new shot.
    if elapsed - since < 0.08 then return "settling" end
    return "protected"
end

local function fadeMode(self, w, pc, current, cam, dt)
    if not self.CurPlayerPos or not valid(pc) or not valid(current) or not cam then
        return resetFight("no local player")
    end
    local localPlayer = pc.IsLocalController and pc:IsLocalController()
    if pc.IsLocalController and not localPlayer then return resetFight("other controller") end
    if pc.bCinematicMode then return resetFight("cinematic") end
    if pc.bShowMouseCursor then return resetFight("cursor") end
    if cam:IsObserveCameraActive() then return resetFight("observe") end
    local states = UE.EWorldState
    local state = _SP.WorldStateSystem:GetCurrentWorldState()
    if states.EWS_Normal and state == states.EWS_Normal then
        resetFight("exploration")
        return "exploration"
    end
    local fight = field(states, "EWS_Fight")
    if not fight or state ~= fight then return resetFight("other world state") end
    if localPlayer ~= true then return resetFight("other controller") end
    local ok, why = pcall(checkFight, w, pc, current, cam, dt)
    combat.last = ok and why or "combat check unavailable"
    if combat.last == "protected" then
        if combat.gate ~= "protected" then combat.starts = combat.starts + 1 end
        combat.gate = combat.last
        return "combat"
    end
    if combat.last == "settling" then
        combat.gate = combat.last
    else
        -- Status is saved only on changes at two-second intervals. Keep a
        -- missed steep view across combat exit, even if it lasted briefly.
        if combat.input and math.abs(combat.input) >= 36 then
            combat.blocked, combat.blockInput = combat.last, combat.input
            combat.blockPitch, combat.blockLens = combat.pitch, combat.lens
        end
        resetFight(combat.last)
    end
end
