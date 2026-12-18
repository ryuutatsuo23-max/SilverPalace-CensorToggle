-- Both Aurora editions. The builder places this beside the original
-- fade tick so both modes share ownership, shutdown and error cleanup.
local combat = {gate="waiting", last="unseen", cut="none", starts=0, blocked="none",
    returns=0, refreshes=0, previous="none", pullbacks=0}
local fightPC, fightPawn, fightView, fightManager, fightCam, fightWorld
local since, sign, pullbackAt

local function protectedView()
    return combat.gate == "protected" or combat.gate == "pullback"
end

local function readPitch(rot)
    local v = field(rot, "Pitch")
    if type(v) ~= "number" or v ~= v or math.abs(v) > 720 then return end
    local degrees = (v + 180) % 360 - 180
    if math.abs(degrees) <= 90.01 then return degrees end
end

local function resetFight(why)
    if protectedView() then combat.cut = why end
    combat.gate = why
    pullbackAt = nil
    if since then
        since, sign, fightPC, fightPawn, fightView, fightManager, fightCam, fightWorld = nil
    end
end

-- A battle can end in several game-controlled views. Remember the owner,
-- never a permission to write through those views. After normal play resumes
-- refresh the same request immediately, next frame and at fixed intervals.
-- Otherwise a camera reset one frame late can leave a 250 ms gap.
local recovery = {}
local repeatAt = {0, 0.05, 0.12, 0.24, 0.40}
local function returningOwner(w, pc, current, cam)
    return recovery.world == w and recovery.pc == pc and recovery.pawn == current
        and recovery.camera == cam
end

local function rememberBattle(w, pc, current, cam)
    if not recovery.last or not returningOwner(w, pc, current, cam) then
        recovery = {world=w, pc=pc, pawn=current, camera=cam}
    end
    recovery.last = elapsed
end

local function recoverExploration(w, pc, current, cam, dt)
    if not recovery.last and not recovery.started then return end
    if not returningOwner(w, pc, current, cam) or not (dt > 0 and dt <= 0.25) then
        recovery = {}
        return
    end
    if recovery.last then
        combat.returns, combat.previous = combat.returns + 1, combat.gate
        combat.returnDelay = elapsed - recovery.last
        combat.refreshes = 0
        recovery.last, recovery.started, recovery.index = nil, elapsed, 1
    else
        local age = elapsed - recovery.started
        if age > 0.5 then recovery = {}; return end
        if age < repeatAt[recovery.index] then return end
        repeat recovery.index = recovery.index + 1
        until not repeatAt[recovery.index] or age < repeatAt[recovery.index]
        if not repeatAt[recovery.index] then recovery = {} end
    end
    -- Let the existing writer own failures, cleanup and its regular cadence.
    nextCamera = 0
    combat.refreshes = combat.refreshes + 1
end

-- Estimate the blend between the observed fight (0,40) and walking
-- (70,-35) presets. Only extend a continuous protected view. A lens
-- change by itself also occurs in skills.
local function isPullback(view, mgr, y, z, arm, fov, input, pitch)
    if view ~= fightView or mgr ~= fightManager or
       type(arm) ~= "number" or not (arm >= 140 and arm <= 530) or
       type(y) ~= "number" or type(z) ~= "number" or not (y > 3 and y <= 72) or
       not (math.abs(z - (40 - 75 * y / 70)) <= 5 and fov >= 78 and fov <= 91) or
       math.abs(input - pitch) > 6 or input * sign <= 0 or
       call(fightPC, "IsLookInputIgnored") == true then return false end
    if not pullbackAt then
        pullbackAt = elapsed
        combat.pullbacks = combat.pullbacks + 1
        nextCamera = 0
    end
    return elapsed - pullbackAt <= 0.6
end

-- A steep view can be pushed very close by the ground. A minimum camera
-- distance would reject exactly that view. Require matching player tilt
-- and the ordinary fight lens instead. Never infer combat from pitch/FOV.
local function checkFight(w, pc, current, cam, dt)
    combat.input, combat.lens, combat.pitch = nil, nil, nil
    if not (dt > 0 and dt <= 0.25) then return "timing gap" end
    local input = readPitch(call(pc, "GetControlRotation"))
    if not input then return "no control pitch" end
    local active = protectedView()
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
    if type(fov) ~= "number" or not (fov >= 78 and fov <= 91) then return "special lens" end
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
    if active and w == fightWorld and pc == fightPC and current == fightPawn and cam == fightCam
       and isPullback(view, mgr, y, z, field(bone, "SpringArmLength"), fov, input, pitch) then
        return "pullback"
    end
    if fov > 82 then return "special lens" end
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
    pullbackAt = nil
    return "protected"
end

-- A scene can keep its own camera for a few frames after the world state
-- changes. Defer the return requests while that shot still owns the view.
local function sceneStillPlaying(pc, current)
    if call(pc, "IsLookInputIgnored") == true then return true end
    if call(current, "IsAiming") == true then return true end
    local target = call(pc, "GetViewTarget")
    if target and target ~= current and className(target) ~= "SPCameraManagerProxyActor" then
        return true
    end
    local fov = call(field(pc, "PlayerCameraManager"), "GetFOVAngle")
    -- The closest stock walking camera uses 60 degrees.
    return type(fov) == "number" and fov < 59
end

local function fadeMode(self, w, pc, current, cam, dt)
    if (recovery.last and elapsed - recovery.last > 6) or
       (recovery.started and elapsed - recovery.started > 0.5) then recovery = {} end
    if not self.CurPlayerPos or not valid(pc) or not valid(current) or not cam then
        return resetFight("no local player")
    end
    local localPlayer = pc.IsLocalController and pc:IsLocalController()
    if pc.IsLocalController and not localPlayer then return resetFight("other controller") end
    if pc.bCinematicMode then return resetFight("cinematic") end
    if pc.bShowMouseCursor then return resetFight("cursor") end
    if cam:IsObserveCameraActive() then return observeMode(w, pc, current, localPlayer, dt) end
    local states = UE.EWorldState
    local state = _SP.WorldStateSystem:GetCurrentWorldState()
    if states.EWS_Normal and state == states.EWS_Normal then
        if (recovery.last or recovery.started) and localPlayer == true then
            if returningOwner(w, pc, current, cam) and sceneStillPlaying(pc, current) then
                return resetFight("return camera busy")
            end
            recoverExploration(w, pc, current, cam, dt)
        end
        resetFight("exploration")
        return "exploration"
    end
    local fight = field(states, "EWS_Fight")
    if not fight or state ~= fight then return resetFight("other world state") end
    if localPlayer ~= true then return resetFight("other controller") end
    rememberBattle(w, pc, current, cam)
    local ok, why = pcall(checkFight, w, pc, current, cam, dt)
    combat.last = ok and why or "combat check unavailable"
    if combat.last == "pullback" then
        combat.gate = "pullback"
        return "combat"
    end
    if combat.last == "protected" then
        if not protectedView() then combat.starts = combat.starts + 1 end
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
