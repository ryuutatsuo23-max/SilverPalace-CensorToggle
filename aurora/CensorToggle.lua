-- DragoHorse Censor Toggle for Aurora. The pinned navigation dependency comes
-- from Murasaki's Solid Characters v2, distributed with its original license.
-- That build dedicates OnCoreTick to fading. Keep the rest of its class intact.
local Nav = require("DragoHorse_CensorNav_v2")
local shutdown = Nav.OnUnInitialize
local pref, report = "DragoHorse_CensorToggle.txt", "DragoHorse_CensorStatus.txt"
local enabled, lastKey, player, key, saved, lastReport
local world, pawn, camera, reason, config, profile
local fields, meshes, blocked = {}, {}, {}
local elapsed, nextCamera, nextConfig, nextParts, nextReport = 0, 0, 0, 0, 0
local failed, stage, presses = false, "waiting", 0
local crowd, near, cursor, nextQuery, queryState = nil, {}, 1, 0, "waiting"
local classes = {"AHumanFlowActor", "ASceneNPCActor", "APatrolNPC"}

local function valid(obj)
    return obj and obj:IsValid() == true
end

local function readChoice()
    return _SP.LoadManager:LoadFileToString(pref, "DragoHorse_CensorToggle", _SP.PathUtil.DirectoryType.Saved)
end

local function write(name, text)
    return _SP.LoadManager:SaveStringToFile(name, text, _SP.PathUtil.DirectoryType.Saved) ~= false
end

local function choose()
    enabled, presses = not enabled, presses + 1
    local value = enabled and "0" or "1"
    local ok, result = pcall(function() return write(pref, value) and readChoice() == value end)
    saved = ok and result and "yes" or "session only"
end

-- Only report changes. Do not record locations, IDs, player names or quest data.
local function status(force)
    if not force and elapsed < nextReport then return end
    nextReport = elapsed + 2
    local data = table.concat({
        "Censor Toggle Aurora 0.2.0 preview",
        "Censor=" .. (enabled and "off" or "on"), "F6 changes=" .. presses,
        "saved=" .. (saved or "default"), "camera=" .. stage, "view=" .. (profile or "unknown"),
        "pedestrian radius=" .. (fields.CameraHideCheckRadius and "adjusted" or "unchanged"),
        "pedestrian contact=" .. (fields.CollisionFadeRatio and "adjusted" or "unchanged"),
        "NPC lookup=" .. queryState, "NPC parts=" .. (next(meshes) and "adjusted" or "unchanged")
    }, "\n")
    if data ~= lastReport then
        lastReport = data
        pcall(write, report, data)
    end
end

local function restoreField(name)
    if fields[name] == nil then return end
    if valid(config) and config[name] == 1 then
        config[name] = fields[name]
        assert(config[name] == fields[name])
    end
    fields[name] = nil
end

local function releaseConfig()
    local a = pcall(restoreField, "CollisionFadeRatio")
    local b = pcall(restoreField, "CameraHideCheckRadius")
    if not (a and b) then return false end
    config = nil
    return true
end

local function undoPart(mesh, current)
    if valid(mesh) and valid(current.owner) and mesh:GetOwner() == current.owner
        and mesh.DitherByCameraOption == current.wrote then
        mesh:SetDitherByCameraOption(current.old)
        assert(mesh.DitherByCameraOption == current.old)
    end
    meshes[mesh] = nil
end

local function restoreParts(keep)
    local ok = true
    for mesh, current in pairs(meshes) do
        if not keep or not keep[mesh] then
            if not pcall(undoPart, mesh, current) then ok = false end
        end
    end
    return ok
end

local function release()
    local a, b = releaseConfig(), restoreParts()
    if camera then
        local good = pcall(function()
            if camera.IsValid and not camera:IsValid() then return end
            assert(camera:SetIgnoreDither(false, reason) ~= false)
        end)
        if good then camera, reason = nil, nil end
    end
    if not (a and b and not camera) then return false end
    world, pawn, profile, crowd, near = nil, nil, nil, nil, {}
    blocked = setmetatable({}, {__mode="k"})
    nextConfig, nextParts, nextCamera, nextQuery = 0, 0, 0, 0
    cursor, queryState = 1, "idle"
    return true
end

local function suspend(why)
    if camera or config or next(meshes) or world then assert(release()) end
    stage = why
end

local function cls(name)
    local t = UE[name]
    return t and t.StaticClass and t.StaticClass()
end

local function size(a)
    if a.Length then return a:Length() end
    if a.Num then return a:Num() end
    return #a
end

local function item(a, i)
    if a.Get then return a:Get(i) end
    return a[i]
end

-- Same camera profile measurements as our UE4SS 0.1.1 release. No guessed
-- mount state. If UnLua cannot expose the maps, leave contact fading alone.
local function detectProfile()
    local kind = cls("USPCameraProxyComponent")
    if not kind then return end
    local proxies = pawn:K2_GetComponentsByClass(kind)
    if size(proxies) ~= 1 then return end
    local proxy = item(proxies, 1)
    local count = size(proxy.CameraEntryPointData.EPConfigs) + size(proxy.EntryPointConfigMap)
                + size(camera.EntryPointConfigMap)
    if count == 67 then return "mount" end
    if count == 85 or count == 87 then return "foot" end
end

local function currentConfig()
    local manager = _SP.NPCFlowManager
    if not manager then
        local kind = cls("ANPCFlowManager")
        if kind then manager = UE.UGameplayStatics.GetActorOfClass(world, kind) end
    end
    if not valid(manager) or (manager.GetWorld and manager:GetWorld() ~= world) then return end
    local cfg = manager.NPCFlowConfig
    if not valid(cfg) then return end
    local kind = cls("UNPCFlowConfig")
    if kind and not cfg:IsA(kind) then return end
    return cfg
end

local function claim(name, lo, hi)
    local original = config[name]
    if fields[name] ~= nil or type(original) ~= "number" or original ~= original or
       original < lo or original > hi or original == 1 then return end
    fields[name] = original
    config[name] = 1
    assert(config[name] == 1)
end

local function pedestrians()
    local ok, mode = pcall(detectProfile)
    profile = ok and mode or nil
    local found, cfg = pcall(currentConfig)
    if not found then cfg = nil end
    if cfg ~= config then
        assert(releaseConfig())
        config = cfg
    end
    if not config then return end
    if profile ~= "foot" then restoreField("CollisionFadeRatio") end
    local radius = pcall(claim, "CameraHideCheckRadius", 1, 1000)
    local contact = profile ~= "foot" or pcall(claim, "CollisionFadeRatio", 0, 1)
    if not radius or not contact then assert(releaseConfig()) end
end

local function distance2(a, b)
    return (a.X - b.X)^2 + (a.Y - b.Y)^2 + (a.Z - b.Z)^2
end

local function candidate(a, group, center, eye)
    if not valid(a) or a == pawn or a.bHidden ~= false or not a:IsA(group) then return end
    if a.GetWorld and a:GetWorld() ~= world then return end
    if a.IsPlayerControlled and a:IsPlayerControlled() ~= false then return end
    local p = a:K2_GetActorLocation()
    local d, v = distance2(p, center), distance2(p, eye)
    if d <= 140^2 then return d end
    if v <= 320^2 then return 140^2 + v end
end

-- Query just one confirmed pedestrian type per interval. Copy handles only,
-- then sample at most 24 positions per tick. No world-wide mesh enumeration.
local function query()
    local name = classes[cursor]
    cursor = cursor % #classes + 1
    local group = cls(name)
    if not group then
        if queryState == "idle" or queryState == "waiting" then queryState = "class unavailable" end
        return
    end
    local actors = UE.UGameplayStatics.GetAllActorsOfClass(world, group)
    local n = size(actors)
    if n < 0 or n > 512 then queryState = "population limit"; return end
    local list = {}
    for i=1,n do list[i] = item(actors, i) or false end
    crowd = {class=group, list=list, index=1, found={}}
    queryState = "available"
end

local function parts(actor, keep, kind, options)
    local list = actor:K2_GetComponentsByClass(kind)
    local n = size(list)
    if n > 96 then return end
    for i=1,n do
        local m = item(list, i)
        if valid(m) and not blocked[m] and m:GetOwner() == actor and m.bVisible == true
           and m.bHiddenInGame == false and m.bOwnerNoSee == false and m.SetDitherByCameraOption then
            local current, old = meshes[m], m.DitherByCameraOption
            if current and (current.owner ~= actor or old ~= current.wrote) then
                meshes[m], blocked[m] = nil, true
            elseif current then
                keep[m] = true
            elseif old == options.FollowMesh or old == options.ForceOn then
                meshes[m] = {owner=actor, old=old, wrote=options.ForceOff}
                m:SetDitherByCameraOption(options.ForceOff)
                if m.DitherByCameraOption == options.ForceOff then keep[m] = true
                else blocked[m] = true end
            end
        end
    end
end

local function nearby()
    local center = pawn:K2_GetActorLocation()
    local eye = player.PlayerCameraManager:GetCameraLocation()
    if distance2(center, eye) > 1000^2 then return end
    local options, kind = UE.EDitherByCameraOption, cls("USkinnedMeshComponent")
    if not kind or not options or not options.ForceOff or not options.ForceOn or
       not options.FollowMesh or options.ForceOff == options.ForceOn or
       options.ForceOff == options.FollowMesh then return end
    if not crowd and elapsed >= nextQuery then
        nextQuery = elapsed + 0.50
        query()
    end
    if crowd then
        local last = math.min(crowd.index + 23, #crowd.list)
        for i=crowd.index,last do
            local actor = crowd.list[i]
            local ok, rank = pcall(candidate, actor, crowd.class, center, eye)
            if ok and rank then
                local found = crowd.found
                local slot = math.min(#found+1, 25)
                while slot > 1 and rank < found[slot-1].rank do
                    if slot <= 24 then found[slot] = found[slot-1] end
                    slot = slot-1
                end
                if slot <= 24 then found[slot] = {actor=actor, rank=rank} end
            end
        end
        crowd.index = last + 1
        if last == #crowd.list then
            -- Retain the last complete result until the next is ready. This
            -- avoids flicker while spreading a busy street over several ticks.
            for actor, record in pairs(near) do
                if record.class == crowd.class then near[actor] = nil end
            end
            for _, row in ipairs(crowd.found) do
                near[row.actor] = {class=crowd.class, expires=elapsed+3.5}
            end
            crowd = nil
        end
    end
    if elapsed < nextParts then return true end
    nextParts = elapsed + 0.16
    local choice, keep = {}, {}
    for actor, record in pairs(near) do
        local ok, rank = pcall(candidate, actor, record.class, center, eye)
        if ok and rank and record.expires > elapsed then
            choice[#choice+1] = {actor=actor, rank=rank}
        else near[actor] = nil end
    end
    table.sort(choice, function(a,b) return a.rank < b.rank end)
    for i=1,math.min(8,#choice) do pcall(parts, choice[i].actor, keep, kind, options) end
    return restoreParts(keep)
end

local function input(pc)
    if not key then
        key = UE.EKeys and UE.EKeys.F6
        if not key then key = UE.FKey(); key.KeyName = "F6" end
    end
    local down = pc:IsInputKeyDown(key)
    assert(type(down) == "boolean")
    local pressed = lastKey == false and down
    lastKey = down
    if pressed then choose() end
end

local function tick(self, dt)
    elapsed = elapsed + math.min(1, math.max(0, dt))
    local w = _SP.GetWorld()
    local pc = w and UE.UGameplayStatics.GetPlayerController(w, 0)
    local cam = _SP.CameraSystem
    local current = pc and pc.Pawn
    if not self.CurPlayerPos or not valid(pc) or not valid(current) or
       (pc.IsLocalController and not pc:IsLocalController()) or pc.bCinematicMode or
       pc.bShowMouseCursor or not cam or cam:IsObserveCameraActive() or
       not UE.EWorldState.EWS_Normal or _SP.WorldStateSystem:GetCurrentWorldState() ~= UE.EWorldState.EWS_Normal then
        lastKey = nil
        return suspend("paused")
    end
    if enabled == nil then
        local ok, value = pcall(readChoice)
        -- An enabled Aurora entry starts solid, like the successful baseline.
        enabled = not (ok and value == "1")
    end
    if pc ~= player then player, lastKey = pc, nil end
    local ok = pcall(input, pc)
    if not ok then lastKey = nil end
    if not enabled then return suspend("normal fading") end
    if world ~= w or current ~= pawn or cam ~= camera then
        assert(release())
        reason = assert(UE.ECameraIgnoreDitherReason.CameraDebugger)
        world, pawn, camera = w, current, cam
    end
    if elapsed >= nextCamera then
        nextCamera = elapsed + 0.25
        assert(camera:SetIgnoreDither(true, reason) ~= false)
    end
    stage = ok and "solid requested" or "solid, input unavailable"
    if elapsed >= nextConfig then
        nextConfig = elapsed + 1
        pedestrians()
    end
    if crowd or elapsed >= nextParts then
        local worked, held = pcall(nearby)
        if not worked or not held then
            crowd, near, queryState = nil, {}, "unavailable"
            nextParts, nextQuery = elapsed + 2, elapsed + 2
            assert(restoreParts())
        end
    end
end

local function cleanup()
    for _=1,3 do if release() then return true end end
    return false
end

function Nav:OnCoreTick(dt)
    if failed then return end
    local before = presses
    if not pcall(tick, self, dt) then
        failed = true
        stage = cleanup() and "paused after error" or "restore failed, restart game"
    end
    status(failed or before ~= presses)
end

function Nav:OnUnInitialize(...)
    lastKey, player = nil, nil
    if not cleanup() then
        failed, stage = true, "restore failed, restart game"
        status(true)
    end
    return shutdown(self, ...)
end

return Nav
