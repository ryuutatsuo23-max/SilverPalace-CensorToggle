-- Private Aurora preview. Inserted after the v0.3.0 combat helpers. The
-- existing tick owns the camera request, restoration and shutdown.
local observeStage = "observe solid requested"
local closeView = {starts=0, last="unseen", blocked="none", profile="unknown"}

local function checkObserve(w, pc, current, localPlayer, dt)
    if localPlayer ~= true or not w or field(pc, "Pawn") ~= current then return "owner" end
    if not (dt > 0 and dt <= 0.25) then return "timing gap" end
    local normal = field(UE.EWorldState, "EWS_Normal")
    if not normal or call(_SP.WorldStateSystem, "GetCurrentWorldState") ~= normal then
        return "world state"
    end
    -- Never use the Observe flag to carry a combat request through a cut.
    if recovery.started or (recovery.last and elapsed - recovery.last < 0.5) then
        return "battle return"
    end
    if field(current, "IsAiming") and call(current, "IsAiming") ~= false then return "aim" end
    if field(pc, "IsLookInputIgnored") and call(pc, "IsLookInputIgnored") ~= false then
        return "look locked"
    end
    local mgr = field(pc, "PlayerCameraManager")
    local view = call(pc, "GetViewTarget")
    if call(mgr, "IsValid") ~= true or call(view, "IsValid") ~= true then return "no view" end
    if view ~= current and className(view) ~= "SPCameraManagerProxyActor" then
        return "other view"
    end
    -- Observe uses 60 degrees on foot and 65 on horseback. Allow a blend
    -- from the regular lens, but exclude the observed Ultimate close-up.
    local fov = call(mgr, "GetFOVAngle")
    closeView.lens = type(fov) == "number" and fov > 0 and fov < 180 and fov or nil
    if not closeView.lens or not (fov >= 59 and fov <= 95) then return "special lens" end
end

local function observeMode(w, pc, current, localPlayer, dt)
    closeView.lens = nil
    local ok, why = pcall(checkObserve, w, pc, current, localPlayer, dt)
    if not ok then why = "check unavailable" end
    if why then
        closeView.last, closeView.blocked = why, why
        return resetFight("observe " .. why)
    end
    resetFight("observe")
    return "observe"
end

local function enterObserve()
    -- A handoff resets nextCamera even when both owners use Observe.
    if stage == observeStage and nextCamera > 0 then return end
    -- Restore pedestrian settings once, as in Preview 1. Do not release
    -- the camera itself or scan the crowd during a close inspection.
    assert(releaseConfig() and restoreParts())
    crowd, near, cursor, flowActor = nil, {}, 1, nil
    nextQuery, nextParts, nextConfig, nextCamera = 0, 0, 0, 0
    queryState, flowState = "idle", "idle"
    local ok, mode, source = pcall(detectProfile)
    profile, evidence = ok and mode or nil, source or "unavailable"
    if profile then seen[profile] = true end
    if profile == "foot" then lastFoot = pawn end
    closeView.profile = profile or "unknown"
end

local function markObserve()
    -- Only count entries after SetIgnoreDither succeeded. Keep the last
    -- result across Alt-Tab and exit so short visits remain visible.
    if stage ~= observeStage then closeView.starts = closeView.starts + 1 end
    stage, closeView.last = observeStage, "requested"
end
