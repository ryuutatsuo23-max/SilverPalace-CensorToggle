-- F6 is a separate camera from Observe. Never infer photography from a
-- missing pawn, a key press, lens distance, cursor or world state alone.
local photoStage = "photo solid requested"
local nextProbe, nextScreen = 0, 0
local screen, lensManager, detached, opening
local uiWait, lensWait = 0.50, 0.45
local holdingCursor = false
local frozen, lastReal, slowUI

local function gameplay(name, w)
    local fn = field(field(UE, "UGameplayStatics"), name)
    if fn then
        local ok, value = pcall(fn, w)
        if ok then return value end
    end
end

-- A paused scene can still deliver UI updates with zero game delta.
-- Advance only this mod's clocks, only on that local UI. Never unpause,
-- change time dilation, or run a second update loop.
local function photoDelta(dt)
    slowUI = false
    local ui = field(UE.EWorldState, "EWS_UISystem")
    if not ui or not player or not lastWorld
        or (not frozen and field(player, "bShowMouseCursor") ~= true)
        or call(_SP.WorldStateSystem, "GetCurrentWorldState") ~= ui then
        lastReal = nil
        return dt
    end
    slowUI = true
    local now = gameplay("GetRealTimeSeconds", lastWorld)
    local previous = lastReal
    lastReal = type(now) == "number" and now == now and now or nil
    if lastReal and previous and lastReal > previous then return lastReal - previous end
    -- Some bindings expose no real clock. Limit work by UI frame count.
    return 1/120
end

local function clearLensHistory()
    if photo.frozen == "active" then photo.frozen = "ended" end
    screen, lensManager, detached = nil, nil, nil
    frozen, lastReal = nil, nil
    origin.actor, origin.body, origin.moved = nil, nil, nil
    origin.manager, origin.cam, origin.at = nil, nil, nil
    origin.X, origin.Y, origin.Z = nil, nil, nil
end

-- A cursor can mean the game lost focus, or that a menu took over. Only
-- continue an already active exploration view, including its mesh ownership.
-- A cursor cannot start a request or resume a suspended one.
local function checkCursor(w, pc, current, cam)
    local states = UE.EWorldState
    local state = call(_SP.WorldStateSystem, "GetCurrentWorldState")
    if state == nil then background.state = "unavailable"; return "no state" end
    if state ~= field(states, "EWS_Normal") then
        background.state = state == field(states, "EWS_UISystem") and "UI" or "other"
        return "outside exploration"
    end
    background.state = "normal"
    if stage ~= "solid requested" or w ~= world or pc ~= player or current ~= pawn or
        cam ~= camera or call(pc, "IsLocalController") ~= true then return "owner changed" end
    if cam:IsObserveCameraActive() or field(cam, "bDialogueCameraActive") or
        call(current, "IsAiming") == true then return "special camera" end
    local manager = field(pc, "PlayerCameraManager")
    if manager ~= origin.manager or call(manager, "IsValid") ~= true then return "manager" end
    local target = call(pc, "GetViewTarget")
    if call(target, "IsValid") ~= true or
        (target ~= current and className(target) ~= "SPCameraManagerProxyActor") then
        return "other target"
    end
    local lens = call(manager, "GetFOVAngle")
    if type(lens) ~= "number" or not (lens >= 59 and lens <= 120) then return "special lens" end
    return "retained"
end

local function cursorMode(mode, w, pc, current, cam)
    if not mode and combat.gate == "cursor" then
        local ok, result = pcall(checkCursor, w, pc, current, cam)
        background.check = ok and result or "check unavailable"
        if background.check == "retained" then
            if not holdingCursor then background.holds = background.holds + 1 end
            holdingCursor = true
            resetFight("exploration cursor")
            return "exploration"
        end
    end
    holdingCursor = false
    return mode
end

local function activeFlag(cam)
    local core = field(cam, "CoreModule")
    local proxy = call(cam, "GetPhotoDummyCameraProxy")
        or call(core, "GetPhotoDummyCameraProxy") or field(cam, "PhotoCameraProxy")
        or field(core, "PhotoCameraProxy")
    local value = field(proxy, "bPhotoCameraActive")
    if type(value) == "boolean" then return value, "photo proxy" end
    value = field(cam, "bPhotoCameraActive")
    if type(value) == "boolean" then return value, "camera system" end
    value = field(core, "bPhotoCameraActive")
    if type(value) == "boolean" then return value, "camera core" end
    value = call(cam, "IsPhotoCameraActive")
    if type(value) == "boolean" then return value, "photo query" end
    return nil, proxy and "proxy without flag" or "no proxy"
end

-- Some bindings only publish the photo screen. Read visible top-level
-- widgets for the local owner only. A gallery, thumbnail or generic UI
-- is not evidence that the game is taking a photo.
local photoPanels = {"UMG_Photo", "UMG_Photo_PC", "UMG_PhotoMain", "UMG_PhotoMain_PC",
    "UMG_PhotoPanel", "UMG_PhotoPanel_PC", "UMG_PhotoMode", "UMG_PhotoMode_PC",
    "UMG_TakePhoto", "UMG_TakePhoto_PC"}
local photoClasses = {}
for _, id in ipairs(photoPanels) do photoClasses[id:lower():gsub("_", "") .. "c"] = true end

local function localPanel(widget, pc)
    if call(widget, "IsValid") ~= true or call(widget, "GetOwningPlayer") ~= pc
        or call(widget, "IsInViewport") ~= true or call(widget, "IsVisible") ~= true then return end
    local name = className(widget)
    if not name then return end
    return (name:lower():gsub("_", ""))
end

local function photoScreen(pc, checkMenus)
    if screen and photoClasses[localPanel(screen, pc)] then return true end
    screen = nil
    if elapsed < nextScreen then return end
    nextScreen = elapsed + 1
    local get = field(field(UE, "UWidgetBlueprintLibrary"), "GetAllWidgetsOfClass")
    local kind = cls("UUserWidget")
    if not get or not kind then return end
    local widgets = get(pc, nil, kind, true)
    local n = size(widgets)
    if not n then return end
    for i=1,math.min(24,n) do
        local widget = item(widgets, i)
        local name = localPanel(widget, pc)
        if name and photoClasses[name] then screen = widget end
        if checkMenus and name and (name:find("worldmap",1,true) or name:match("^umgmap")
           or name:find("photogallery",1,true) or name:find("photoalbum",1,true)
           or name:find("inventory",1,true) or name:find("dialogue",1,true)) then
            screen = nil
            return false, "other panel"
        end
    end
    return screen ~= nil
end

local function coord(x)
    return type(x) == "number" and math.abs(x) < 1e9
end

-- The walking F6 transition can leave both the pawn and navigation
-- position intact. Bind the check to one continuous local UI visit.
-- Sample the camera even if the worker starts outside the gameplay
-- radius. A pending sample never authorizes a new mesh or radius write.
local function frozenLens(w, pc, current, cam, mgr, eye, active)
    if not frozen then
        if stage ~= "solid requested" or world ~= w or current ~= pawn
            or current ~= origin.actor or cam ~= origin.cam or mgr ~= origin.manager
            or not origin.at or elapsed - origin.at > 0.75
            or recovery.started or recovery.last then return "no exploration sample" end
        frozen = {actor=current, start=elapsed, walking=origin.moved and elapsed-origin.moved <= 0.35}
    end
    local f = frozen
    if f.actor ~= current or cam ~= origin.cam or mgr ~= origin.manager
        or distance2(eye, origin) > 4000^2 then return "owner or scene changed" end
    local fov = call(mgr, "GetFOVAngle")
    if not coord(fov) or fov < 5 or fov > 160 then return "invalid field of view" end
    local target = call(pc, "GetViewTarget")
    if call(target, "IsValid") ~= true then return "invalid target" end
    local kind = target ~= current and className(target)
    if target ~= current and kind ~= "SPCameraManagerProxyActor"
        and kind ~= "SPPhotoDummyCameraProxy" and kind ~= "SPPhotoCameraActor" then
        return "other target"
    end
    if active == true then return "active", "retained camera flag" end
    if f.signal == "retained camera flag" then return "flag lost" end
    -- Check for a late photo panel, then stop enumerating widgets in idle
    -- menus. A cached, visible screen can still be validated directly.
    if f.signal == "retained photo screen" or (not f.signal and elapsed-f.start <= 1.5) then
        local visible, blockedBy = photoScreen(pc, true)
        if blockedBy then return blockedBy end
        if visible then return "active", "retained photo screen" end
        if f.signal then return "screen closed" end
    end
    if f.next and elapsed < f.next then return f.signal and "active" or f.result, f.signal end
    f.next = elapsed + 0.05
    local body = call(current, "K2_GetActorLocation")
    if not body or not (coord(body.X) and coord(body.Y) and coord(body.Z)) then
        return "no position"
    end
    local paused = slowUI or gameplay("IsGamePaused", w) == true
    if not paused then
        local rate = gameplay("GetGlobalTimeDilation", w)
        paused = coord(rate) and rate >= 0 and rate < 0.01
    end
    if f.signal then
        if not paused and f.signal == "paused lens" then return "pause ended" end
        if distance2(body, f.body) > 2^2 then return "player resumed" end
        return "active", f.signal
    end
    if not f.body and elapsed - f.start <= 0.1 and distance2(body, origin.body) >= 2^2 then
        f.walking = true
    end
    if not paused and not f.walking then
        f.result = "no freeze evidence"
        f.next = elapsed + 0.25
        return f.result
    end
    -- Ignore opening animations. Require a still pawn and at least two
    -- independent lens movements after settling. A menu zoom, a single
    -- camera cut or a frozen scene with a stationary lens is insufficient.
    if not f.body or distance2(body, f.body) > 2^2 or elapsed - f.start < 0.35 then
        f.body = {X=body.X,Y=body.Y,Z=body.Z}
        f.eye = {X=eye.X,Y=eye.Y,Z=eye.Z}
        f.still, f.steps, f.travel = elapsed, 0, 0
        f.result = "settling player"
    else
        local d = distance2(eye, f.eye)
        if d > 400^2 then
            f.steps, f.travel, f.still = 0, 0, elapsed
        elseif d >= 2^2 then
            f.steps, f.travel = f.steps+1, f.travel+math.sqrt(d)
        end
        if d >= 2^2 then f.eye.X, f.eye.Y, f.eye.Z = eye.X, eye.Y, eye.Z end
        f.result = "waiting for travel"
        if elapsed-f.still >= 0.15 and f.steps >= 2 and f.travel >= 20 then
            return "active", paused and "paused lens" or "walking freeze"
        end
    end
    return f.result
end

-- Global's F6 view can detach the pawn without publishing the photo proxy.
-- Require a handoff from the same local exploration camera into the UI
-- state, followed by actual movement of that lens inside the same scene.
-- Copy numbers because a returned FVector may be reused by the game.
local function movingLens(cam, mgr, eye)
    if photo.gap ~= "pawn" or photo.state ~= "UI" then return "unconfirmed" end
    if not origin.at or cam ~= origin.cam or mgr ~= origin.manager then return "no handoff" end
    if distance2(eye, origin) > 4000^2 then return "outside scene" end
    local fov = call(mgr, "GetFOVAngle")
    if not coord(fov) or not (fov >= 5 and fov <= 160) then return "invalid field of view" end
    if not detached then
        if elapsed - origin.at > 1.5 then return "late handoff" end
        detached = {X=eye.X, Y=eye.Y, Z=eye.Z, fov=fov, at=elapsed}
    end
    if not detached.signal then
        if elapsed - detached.at < 0.12 then return "settling lens" end
        if distance2(eye, detached) >= 5^2 then detached.signal = "detached movement"
        elseif math.abs(fov - detached.fov) >= 1 then detached.signal = "detached zoom"
        else return "waiting for movement" end
    end
    photo.signal = detached.signal
end

-- Share only an existing exploration request with the same local camera.
-- photoLens has already checked the world, controller and special views.
local function sameView(w, cam, mgr, eye)
    -- Check sample age on admission. While waiting, validate ownership
    -- and distance every tick without aging out a deliberately frozen sample.
    local start = opening and opening.start or elapsed
    return stage == "solid requested" and w == world and camera == cam and reason
        and mgr == origin.manager and cam == origin.cam and origin.at
        and start - origin.at <= 0.75 and distance2(eye, origin) <= 4000^2
        and not recovery.started and not recovery.last
end

-- Keep the result through a later fresh request. The status writer samples
-- changes every two seconds and would otherwise miss short interruptions.
local function finishOpening(result)
    if not opening then return end
    local split = opening.lens or elapsed
    local uiMs = math.floor((split - opening.start) * 1000 + 0.5)
    local lensMs = math.floor((elapsed - split) * 1000 + 0.5)
    photo.wait = result .. " UI " .. uiMs .. "ms lens " .. lensMs .. "ms"
    photo.handoff = result
    opening = nil
end

local function photoLens(self, w, pc, current, cam, dt)
    if not w or w ~= lastWorld then return nil, "world changed" end
    if not pc or call(pc, "IsValid") ~= true then return nil, "no controller" end
    if pc ~= player or call(pc, "IsLocalController") ~= true then return nil, "other controller" end
    if not cam then return nil, "no camera system" end
    local hasPawn = call(current, "IsValid") == true
    photo.gap = not hasPawn and "pawn" or not self.CurPlayerPos and "navigation" or "none"
    if pc.bCinematicMode then return nil, "cinematic" end
    if field(cam, "bDialogueCameraActive") or cam:IsObserveCameraActive() then
        return nil, "other camera"
    end
    if not (dt > 0 and dt <= 0.25) then return nil, "timing" end
    if hasPawn and call(current, "IsAiming") then return nil, "aim" end
    local states = UE.EWorldState
    local state = call(_SP.WorldStateSystem, "GetCurrentWorldState")
    if state == nil then return nil, "state unavailable" end
    if state == field(states, "EWS_Normal") then photo.state = "normal"
    elseif state == field(states, "EWS_UISystem") then photo.state = "UI"
    elseif state == field(states, "EWS_Focus") then photo.state = "focus"
    else photo.state = "other"; return nil, "other state" end
    local active, source = activeFlag(cam)
    photo.signal = source
    if active == false then return nil, "inactive" end
    local mgr = field(pc, "PlayerCameraManager")
    if call(mgr, "IsValid") ~= true then return nil, "no manager" end
    local eye = call(mgr, "GetCameraLocation")
    if not eye or not (coord(eye.X) and coord(eye.Y) and coord(eye.Z)) then
        return nil, "no lens"
    end
    -- Right-drag can hide the cursor without leaving the same UI view.
    -- A hidden cursor can continue this check, never initiate it.
    if (pc.bShowMouseCursor or frozen) and photo.state == "UI" and photo.gap == "none" then
        local result, signal = frozenLens(w, pc, current, cam, mgr, eye, active)
        photo.frozen = result
        if signal then
            frozen.signal, photo.signal = signal, signal
            return eye, mgr
        end
        if result ~= "settling player" and result ~= "waiting for travel"
            and result ~= "no freeze evidence" then
            frozen = nil
            return nil, result
        end
    elseif frozen then
        if frozen.signal or elapsed - frozen.start > 0.75 then clearLensHistory() end
        frozen = nil
    end
    -- Some frames show the UI before the pawn detaches. Only keep an
    -- already covered NPC on the original gameplay view during this lead-in.
    if active == nil and photo.state == "UI" and hasPawn and current == pawn
        and next(meshes) and not detached and sameView(w, cam, mgr, eye) then
        local target = call(pc, "GetViewTarget")
        local fov = call(mgr, "GetFOVAngle")
        if call(target, "IsValid") == true and (target == current or
            className(target) == "SPCameraManagerProxyActor") and coord(fov)
            and fov >= 59 and fov <= 120 then
            return eye, mgr, "awaiting detachment"
        end
    end
    if (pc.bShowMouseCursor or frozen) and photo.gap == "none" then return nil, "cursor" end
    if active ~= true then
        if photo.gap == "none" then return nil, "unconfirmed" end
        if not detached and photoScreen(pc) then
            photo.signal = "photo screen"
        else
            local why = movingLens(cam, mgr, eye)
            if why == "settling lens" or why == "waiting for movement" then
                return eye, mgr, why
            end
            if why then return nil, why end
        end
    end
    return eye, mgr
end

local function photoTick(self, w, pc, current, cam, dt)
    local eye, manager, pending = photoLens(self, w, pc, current, cam, dt)
    if not eye then photo.check = manager; return false end
    if pending then
        photo.check = pending
        -- No new writes, actor queries or claims until the lens is confirmed.
        if not sameView(w, cam, manager, eye) then return false end
        if not opening then opening = {start=elapsed} end
        -- Start the lens clock once, when the pawn actually detaches. A
        -- slow UI should not consume the time needed to see the zoom.
        if pending ~= "awaiting detachment" and not opening.lens then
            opening.lens = elapsed
        end
        local age = elapsed - opening.start
        if age >= uiWait + lensWait or (not opening.lens and age >= uiWait)
            or (opening.lens and elapsed - opening.lens >= lensWait) then
            finishOpening("expired")
            return false
        end
        photo.handoff = "pending"
        resetFight("photo handoff")
        return true
    end
    local entering = stage ~= photoStage or camera ~= cam or manager ~= lensManager
    if entering then
        if sameView(w, cam, manager, eye) then
            -- Re-rank the existing shortlist around the lens immediately.
            -- Keep mesh ownership and the camera reason. pedestrians(true)
            -- restores the walking and horse contact fields on this tick.
            pawn, profile, crowd = nil, nil, nil
            pawnType, mapState = "unknown", "idle"
            nextConfig, nextParts, nextCamera = 0, 0, 0
            -- A distant gameplay camera can defer searches for two seconds.
            -- That backoff belongs to the old lens, unlike a recent query.
            if queryState == "unavailable" then nextQuery = 0 end
            photo.handoff = opening and "retained" or "direct"
        else
            assert(release())
            finishOpening("cancelled")
            photo.handoff = "fresh"
        end
        world, camera, lensManager = w, cam, manager
        reason = assert(UE.ECameraIgnoreDitherReason.CameraDebugger)
        cursor = 3 -- SceneNPCActor first. Keep the existing staggered query budget.
        photo.coverage = "waiting"
    end
    if elapsed >= nextCamera then
        nextCamera = elapsed + 0.25
        assert(camera:SetIgnoreDither(true, reason) ~= false)
    end
    if elapsed >= nextConfig then
        nextConfig = elapsed + 1
        pedestrians(true)
    end
    if crowd or elapsed >= nextParts then
        assert(nearby(eye))
        if next(meshes) then photo.coverage = "nearby mesh"
        elseif photo.coverage == "waiting" then photo.coverage = "no nearby mesh" end
    end
    if entering then
        if opening then
            finishOpening("retained")
            photo.handoffs = photo.handoffs + 1
        end
        photo.starts = photo.starts + 1
        if frozen and frozen.signal then photo.frozenStarts = photo.frozenStarts + 1 end
    end
    stage, photo.check = photoStage, "requested"
    resetFight("photo")
    return true
end

local function handlePhoto(mode, self, w, pc, current, cam, dt)
    local running = stage == photoStage
    local uiCursor = combat.gate == "cursor" and background.state == "UI"
    local possible = not mode and (combat.gate == "no local player" or combat.gate == "other world state"
        or (uiCursor and (stage == "solid requested" or frozen ~= nil)))
    if possible and (running or opening or elapsed >= nextProbe or
        (frozen and combat.gate == "no local player")) then
        local ok, active = pcall(photoTick, self, w, pc, current, cam, dt)
        if ok and active then return true end
        if not ok then
            photo.check = "photo call failed"
            assert(release())
        end
        if frozen and photo.check ~= "cursor" and photo.check ~= "awaiting detachment" then
            frozen = nil
        end
        if photo.check ~= "waiting for movement" and photo.check ~= "settling lens" then
            detached = nil
            if running or photo.check == "outside scene" or
                (opening and photo.check ~= "awaiting detachment") then clearLensHistory() end
        end
        local tracking = detached or (frozen and frozen.result ~= "no freeze evidence")
        nextProbe = elapsed + (ok and (tracking and 0.05 or 0.20) or 2)
        if photo.check == "awaiting detachment" then nextProbe = 0 end
    elseif not possible then
        frozen = nil
        -- The UI can claim the cursor just before F6 releases the pawn.
        -- Allow that short handoff to carry a sample, never an active write.
        local keepSample = uiCursor
            and w == lastWorld and pc == player and origin.at and elapsed - origin.at <= 0.75
        if running or (mode ~= "exploration" and not keepSample) then clearLensHistory() end
        detached = nil
        nextProbe, nextScreen = 0, 0
    end
    if opening then finishOpening("cancelled") end
    if running then assert(release()) end
    screen, lensManager = nil, nil
    return false
end
