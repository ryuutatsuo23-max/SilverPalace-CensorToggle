-- DragoHorse Censor Toggle for Aurora. The pinned navigation dependency comes
-- from Murasaki's Solid Characters v2, distributed with its original license.
-- That build dedicates OnCoreTick to fading. Keep the rest of its class intact.
local Nav = require("DragoHorse_CensorNav_v2")
local shutdown = Nav.OnUnInitialize
-- Loading this PAK through Aurora is the only opt-in. The status file is
-- output only, so a previous preview's saved choice cannot disable the PAK.
local report = "DragoHorse_CensorStatus.txt"
local player, lastReport
local world, pawn, camera, reason, config, profile
local fields, meshes, blocked = {}, {}, {}
local elapsed, nextCamera, nextConfig, nextParts, nextReport = 0, 0, 0, 0, 0
local failed, stage = false, "waiting"
local crowd, near, cursor, nextQuery, queryState = nil, {}, 1, 0, "waiting"
local walkers = "AHumanFlowActor"
local characters = "ANPCCharacter"
local classes = {walkers, characters, "ASceneNPCActor", "APatrolNPC"}
local sources, registry = {}, "waiting"
local moving = {foot="none", mount="none", unknown="none"}
local lastFlow = {foot="none", mount="none"}
local lastFoot, lastWorld, flowActor
local evidence, pawnType, flowState, mapState = "idle", "unknown", "idle", "idle"
local seen = {foot=false, mount=false}
local crossings = {foot="none", mount="none", unknown="none"}
local retried = false

local function valid(obj)
    return obj and obj:IsValid() == true
end

-- A reflected property can be absent, nil or raise on access, depending on
-- the binding. Keep optional probes independent of the working camera tick.
local function lookup(o, k) return o[k] end
local function field(o, k)
    if not o then return end
    local ok, value = pcall(lookup, o, k)
    if ok then return value end
end

local function call(o, k, ...)
    local fn = field(o, k)
    if fn then
        local ok, result = pcall(fn, o, ...)
        if ok then return result end
    end
end

local function write(name, text)
    return _SP.LoadManager:SaveStringToFile(name, text, _SP.PathUtil.DirectoryType.Saved) ~= false
end

-- Only report changes. Do not record locations, IDs, player names or quest data.
local function status(force)
    if not force and elapsed < nextReport then return end
    nextReport = elapsed + 2
    local data = table.concat({
        "Censor Toggle Aurora 0.2.2 preview",
        "control=Aurora only", "camera=" .. stage, "view=" .. (profile or "unknown"),
        "profile source=" .. evidence, "pawn class=" .. pawnType, "camera maps=" .. mapState,
        "foot seen=" .. (seen.foot and "yes" or "no"), "mount seen=" .. (seen.mount and "yes" or "no"),
        "game system=" .. registry, "flow config=" .. flowState,
        "foot flow=" .. lastFlow.foot, "mount flow=" .. lastFlow.mount,
        "HumanFlowActor=" .. (sources[walkers] or "waiting"),
        "NPCCharacter=" .. (sources[characters] or "waiting"),
        "SceneNPCActor=" .. (sources.ASceneNPCActor or "waiting"),
        "PatrolNPC=" .. (sources.APatrolNPC or "waiting"),
        "foot moving NPC=" .. moving.foot, "mount moving NPC=" .. moving.mount,
        "unclassified moving NPC=" .. moving.unknown,
        "walker reset retried=" .. (retried and "yes" or "no"),
        "foot crossing=" .. crossings.foot, "mount crossing=" .. crossings.mount,
        "unclassified crossing=" .. crossings.unknown,
        "NPC lookup=" .. queryState, "NPC parts=" .. (next(meshes) and "adjusted" or "unchanged")
    }, "\n")
    if data ~= lastReport then
        local ok, written = pcall(write, report, data)
        if ok and written then lastReport = data end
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
    local c = pcall(restoreField, "HorseCollisionFadeRadius")
    if not (a and b and c) then return false end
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
    flowActor, evidence, pawnType, flowState, mapState = nil, "idle", "unknown", "idle", "idle"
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
    local get = field(field(UE, name), "StaticClass")
    if get then
        local ok, kind = pcall(get)
        if ok then return kind end
    end
end

local function size(a, map)
    if not a then return end
    local n = call(a, "Num") or call(a, "Length")
    if type(n) == "number" then return n end
    if map and type(a) == "table" then
        local count = 0
        for _ in pairs(a) do
            count = count + 1
            if count > 87 then break end
        end
        return count
    end
    return #a
end

local function item(a, i)
    if field(a, "Get") then return a:Get(i) end
    return a[i]
end

local function className(obj)
    local kind = call(obj, "GetClass")
    if not kind then return end
    local name = call(kind, "GetName") or call(call(kind, "GetFName"), "ToString")
    if not name then
        local get = field(field(UE, "UKismetSystemLibrary"), "GetObjectName")
        if get then
            local ok, value = pcall(get, kind)
            if ok then name = value end
        end
    end
    if type(name) == "string" and #name <= 80 and name:match("^[%w_]+$") then return name end
end

local function mapProfile(proxy)
    if not proxy then return end
    local a = size(field(field(proxy, "CameraEntryPointData"), "EPConfigs"), true)
    local b = size(field(proxy, "EntryPointConfigMap"), true)
    local c = size(field(camera, "EntryPointConfigMap"), true)
    if not (a and b and c) then mapState = "incomplete"; return end
    local count = a + b + c
    mapState = "total " .. count
    if count == 67 then return "mount" end
    if count == 85 or count == 87 then return "foot" end
end

local function cameraProfile()
    local kind = cls("USPCameraProxyComponent")
    local mode = mapProfile(field(pawn, "CameraProxyComponent"))
    if mode or not kind then return mode end
    local proxies = call(pawn, "K2_GetComponentsByClass", kind)
    for i=1,math.min(size(proxies) or 0, 4) do
        local ok, result = pcall(mapProfile, item(proxies, i))
        if ok and result then return result end
    end
    return mapProfile(call(pawn, "GetComponentByClass", kind))
end

local function isRider(a)
    if not a or a == pawn or not valid(a) or call(a, "GetWorld") ~= world or
       call(a, "GetAttachParentActor") ~= pawn or not field(a, "GetController") then return false end
    local controller = a:GetController()
    return not controller or controller == player
end

local function attachedRider()
    if isRider(lastFoot) then return true end
    local attached = call(pawn, "GetAttachedActors")
    for i=1,math.min(size(attached) or 0, 12) do
        local a = item(attached, i)
        if className(a) == "SPCharacter" and isRider(a) then return true end
    end
end

-- Read the live controller's pawn. A rider can still be attached when a
-- mount exposes the same character base class or lacks the camera maps.
local function detectProfile()
    pawnType, mapState = className(pawn) or "unknown", "unavailable"
    local ok, mode = pcall(cameraProfile)
    if ok and mode == "mount" then return mode, "camera maps" end
    local riderOK, rider = pcall(attachedRider)
    if riderOK and rider then return "mount", "attached rider" end
    if pawnType:find("Mount") or pawnType:find("Horse") then return "mount", "pawn class" end
    if ok and mode == "foot" then return mode, "camera maps" end
    if pawnType == "SPCharacter" then return "foot", "pawn class" end
    local character = cls("ASPCharacter")
    if character and call(pawn, "IsA", character) then return "foot", "character class" end
    return nil, "unrecognized pawn"
end

local function resolve(obj)
    if not obj then return end
    -- Some weak references report IsValid themselves. Only unwrap when
    -- this is not already a reflected UObject.
    if call(obj, "IsValid") == true and (field(obj, "IsA") or field(obj, "GetClass")) then return obj end
    local value = call(obj, "Get")
    if call(value, "IsValid") == true then return value end
end

local function fromManager(manager, source, registered)
    if not manager then return end
    if not registered and not field(manager, "NPCFlowConfig") and field(manager, "Get") then
        manager = resolve(manager)
    end
    if not manager then return end
    if field(manager, "IsValid") and not call(manager, "IsValid") then return end
    if field(manager, "GetWorld") then
        local ownerWorld = call(manager, "GetWorld")
        if ownerWorld ~= world and (ownerWorld or not registered) then
            flowState = "different world"; return
        end
    end
    local cfg = resolve(field(manager, "NPCFlowConfig"))
    if not cfg then flowState = "manager without config"; return end
    local kind = cls("UNPCFlowConfig")
    if not ((kind and call(cfg, "IsA", kind)) or className(cfg) == "NPCFlowConfig") then
        flowState = "unexpected config type"; return
    end
    local name = call(cfg, "GetName") or call(call(cfg, "GetFName"), "ToString")
    if type(name) == "string" and name:match("^Default__") then return end
    flowState = source
    return cfg
end

-- Follow the same game-instance lookup as the bundled navigation module's
-- OnInitialize. NPCFlowManager is a game system, separate from the actors
-- it displays. It can own the live config even with zero HumanFlowActors.
local function gameFlowConfig()
    local instance = field(_SP, "OwningGameInstance") or field(world, "OwningGameInstance")
    if not instance then registry = "instance unavailable"; return end
    if field(instance, "IsValid") and not valid(instance) then registry = "instance expired"; return end
    local current = field(world, "OwningGameInstance")
    if current and current ~= instance then registry = "instance changed"; return end
    local get = field(field(UE, "USPGameSystemManager"), "Get")
    local kind = cls("UNPCFlowManager")
    if not get or not kind then registry = "manager class unavailable"; return end
    local systems = get(instance)
    if not systems or (field(systems,"IsValid") and not valid(systems)) then
        registry = "registry unavailable"; return
    end
    local manager = call(systems, "GetGameSystem", kind)
    if not manager then registry = "flow system unavailable"; return end
    if not valid(manager) or not (call(manager, "IsA", kind) or className(manager) == "NPCFlowManager") then
        registry = "invalid flow system"; return
    end
    registry = "NPCFlowManager found"
    return fromManager(manager, "game system", true)
end

local function isSubclass(kind, base)
    if not kind or not base then return false end
    local check = call(kind, "IsChildOf", base)
    if check ~= nil then return check == true end
    local fn = field(field(UE, "UKismetMathLibrary"), "ClassIsChildOf")
    if not fn then return false end
    local ok, matches = pcall(fn, kind, base)
    return ok and matches == true
end

-- Use named manager references belonging to this world. A walking actor can
-- supply the manager even when the game doesn't export a Lua singleton.
local function currentConfig()
    flowState = "manager unavailable"
    local ok, registered = pcall(gameFlowConfig)
    if not ok then registry = "registry lookup failed"
    elseif registered then return registered end
    local system = field(_SP, "NPCFlowSystem")
    local cfg = fromManager(field(_SP, "NPCFlowManager"), "game manager")
             or fromManager(field(system, "NPCFlowManager"), "flow system")
             or fromManager(field(world, "NPCFlowManager"), "world manager")
             or fromManager(system, "direct flow system")
    if cfg then return cfg end
    if flowActor and call(flowActor, "IsValid") and call(flowActor, "GetWorld") == world then
        local manager = field(flowActor, "NPCFlowManager")
        cfg = fromManager(manager, "walker manager")
        if cfg then return cfg end
        local owner = call(flowActor, "GetOwner")
        if className(owner) == "NPCFlowManager" then
            cfg = fromManager(owner, "walker owner")
            if cfg then return cfg end
        end
    end
    local manager = cls("UNPCFlowManager")
    if not manager then return end
    local library = field(UE, "USubsystemBlueprintLibrary")
    if isSubclass(manager, cls("UWorldSubsystem")) then
        local get = field(library, "GetWorldSubsystem")
        if get then return fromManager(get(world, manager), "world subsystem") end
    elseif isSubclass(manager, cls("UGameInstanceSubsystem")) then
        local get = field(library, "GetGameInstanceSubsystem")
        if get then return fromManager(get(world, manager), "game subsystem") end
    end
end

local function claim(name, lo, hi)
    local original = config[name]
    if fields[name] ~= nil then return original == 1 and "adjusted" or "changed elsewhere" end
    if type(original) ~= "number" or original ~= original or
       original < lo or original > hi then return "unsupported" end
    if original == 1 then return "already 1" end
    fields[name] = original
    config[name] = 1
    assert(config[name] == 1)
    return "adjusted"
end

local function pedestrians()
    local ok, mode, source = pcall(detectProfile)
    profile = ok and mode or nil
    evidence = source or "unavailable"
    if profile then seen[profile] = true end
    if profile == "foot" then lastFoot = pawn end
    local found, cfg = pcall(currentConfig)
    if not found then cfg, flowState = nil, "lookup failed" end
    if cfg ~= config then
        assert(releaseConfig())
        config = cfg
    end
    if not config then
        if profile then lastFlow[profile] = flowState end
        return
    end
    -- This is a pedestrian opacity ratio, including when a rider overlaps a
    -- walker. Never alter physics or change contact settings for unknown views.
    if not profile then restoreField("CollisionFadeRatio") end
    if profile ~= "mount" then restoreField("HorseCollisionFadeRadius") end
    local radius, radiusState = pcall(claim, "CameraHideCheckRadius", 1, 1000)
    local contact, contactState = true, "skipped"
    if profile then contact, contactState = pcall(claim, "CollisionFadeRatio", 0, 1) end
    -- Some horse fade settings belong to scenarios. Never edit scenario data.
    -- Only use a horse radius if it exists directly on this live NPCFlowConfig.
    local horse, horseState = true, "absent"
    if profile == "mount" and type(field(config, "HorseCollisionFadeRadius")) == "number" then
        horse, horseState = pcall(claim, "HorseCollisionFadeRadius", 1, 1000)
    end
    if not radius or not contact or not horse then
        flowState = "adjustment rejected"
        assert(releaseConfig())
        if profile then lastFlow[profile] = flowState end
    elseif profile then
        lastFlow[profile] = flowState .. ", radius " .. radiusState .. ", contact " .. contactState
        if profile == "mount" then lastFlow.mount = lastFlow.mount .. ", horse radius " .. horseState end
    end
end

local function distance2(a, b)
    return (a.X - b.X)^2 + (a.Y - b.Y)^2 + (a.Z - b.Z)^2
end

-- A dedicated flow actor is only one possible representation. Some street
-- NPCs have a pedestrian subtype, others only show movement across samples.
-- Use world-space motion, so rotating the camera or riding past a stationary
-- NPC never classifies it as walking. Keep a short grace period for stops.
local function movement(a, record, p)
    if record.name == walkers then return "flow actor" end
    if not record.checked then
        record.checked = true
        local subtype = field(a, "NPCSubType")
        local types = field(UE, "ENPCSubType")
        if subtype ~= nil and types then
            if subtype == field(types, "eNPC_SubType_Pedestrian_Moving") or
               subtype == field(types, "eNPC_SubType_Pedestrian_Moving_Rainy") then
                record.pedestrian = "moving subtype"
            elseif subtype == field(types, "eNPC_SubType_Pedestrian_Staying") then
                record.standing = true
            end
        end
    end
    if record.pedestrian then return record.pedestrian end
    if record.x then
        local dist = (p.X-record.x)^2 + (p.Y-record.y)^2
        local dt = elapsed - record.sample
        if dt > 0 and dt <= 0.5 and dist >= 2^2 and dist <= (900*dt+2)^2 then
            record.moved = elapsed + 0.8
        elseif dist > (900*dt+2)^2 then record.moved = nil end
    else
        local velocity = call(a, "GetVelocity")
        local vx, vy = field(velocity, "X"), field(velocity, "Y")
        if type(vx) == "number" and type(vy) == "number" then
            local speed = vx*vx + vy*vy
            if speed >= 20^2 and speed <= 900^2 then record.moved = elapsed + 0.8 end
        end
    end
    record.x, record.y, record.sample = p.X, p.Y, elapsed
    if record.moved and elapsed < record.moved then return "motion" end
end

-- Rank actual overlap first, then the line of sight, then camera proximity.
-- Keep a wider shortlist of potential crossings between class lookups. Only
-- actors in the first three bands can have their meshes changed.
local function candidate(a, group, center, eye, forward, record)
    if not valid(a) or a == pawn or a == lastFoot or field(a, "bHidden") == true or not a:IsA(group) then return end
    if field(a, "GetWorld") and a:GetWorld() ~= world then return end
    if field(a, "IsPlayerControlled") and a:IsPlayerControlled() ~= false then return end
    local p = a:K2_GetActorLocation()
    local d, v = distance2(p, center), distance2(p, eye)
    if math.min(d, v) > 1600^2 then return end
    if record then record.walking = movement(a, record, p) end
    local dx, dy, dz = p.X-center.X, p.Y-center.Y, p.Z-center.Z
    local flat = dx*dx + dy*dy
    -- Follow the length of the mount, including a pedestrian brushing its
    -- head or tail. This is only a visibility test, never a physics change.
    local contact = flat
    if forward then
        local t = math.max(-110, math.min(110, dx*forward.X + dy*forward.Y))
        contact = (dx-t*forward.X)^2 + (dy-t*forward.Y)^2
    end
    if contact <= 140^2 and math.abs(dz) <= (profile == "mount" and 240 or 150) then
        return contact, "contact"
    end
    local x, y, z = eye.X-center.X, eye.Y-center.Y, eye.Z-center.Z
    local n = x*x + y*y + z*z
    if n > 1 then
        local t = (dx*x + dy*y + dz*z) / n
        if t >= 0 and t <= 1 and (dx-t*x)^2 + (dy-t*y)^2 <= 85^2 and math.abs(dz-t*z) <= 145 then
            return 140^2 + v, "between"
        end
    end
    if v <= 320^2 then return 2000000 + v, "camera" end
    return 3000000 + math.min(d, v)
end

-- Query just one confirmed pedestrian type per interval. Copy handles only,
-- then sample at most 24 new positions per tick alongside the shortlist.
local function query()
    local name = classes[cursor]
    cursor = cursor % #classes + 1
    local group = cls(name)
    if not group then
        sources[name] = "class unavailable"
        if queryState == "idle" or queryState == "waiting" then queryState = "class unavailable" end
        return
    end
    local actors = UE.UGameplayStatics.GetAllActorsOfClass(world, group)
    local n = size(actors)
    if n < 0 or n > 512 then
        queryState = "population limit"
        sources[name] = queryState
        return
    end
    local list = {}
    for i=1,n do list[i] = item(actors, i) or false end
    sources[name] = n > 0 and "found" or "empty"
    crowd = {class=group, name=name, list=list, index=1, found={}}
    queryState = "available"
end

local function adjustPart(m, row, keep, options, instanced)
    local actor = row.actor
    if not valid(m) or blocked[m] or m:GetOwner() ~= actor or (instanced and m:IsA(instanced)) then return end
    local visible = field(m, "bVisible")
    if visible == nil then visible = call(m, "IsVisible") end
    if visible ~= true or m.bHiddenInGame ~= false or m.bOwnerNoSee ~= false then return end
    local current, old = meshes[m], m.DitherByCameraOption
    -- If contact reset this walker's mesh to its own FollowMesh default,
    -- retry once for this encounter. Never fight an explicit ForceOn change.
    if current and current.owner == actor and not current.retried and row.walking
        and row.band == "contact" and old == options.FollowMesh and old == current.old then
        current.retried, retried = true, true
        m:SetDitherByCameraOption(current.wrote)
        old = m.DitherByCameraOption
    end
    if current and (current.owner ~= actor or old ~= current.wrote) then
        meshes[m], blocked[m] = nil, true
        return
    elseif current then
        keep[m] = true
    elseif old == options.ForceOff then
        return true
    elseif (old == options.FollowMesh or old == options.ForceOn) and m.SetDitherByCameraOption then
        meshes[m] = {owner=actor, old=old, wrote=options.ForceOff}
        m:SetDitherByCameraOption(options.ForceOff)
        if m.DitherByCameraOption == options.ForceOff then keep[m] = true
        else blocked[m] = true end
    end
    return keep[m]
end

local function parts(row, keep, kind, options, instanced)
    local list = row.actor:K2_GetComponentsByClass(kind)
    local n = size(list)
    if n > 96 then return false end
    local covered = false
    for i=1,n do
        local ok, held = pcall(adjustPart, item(list, i), row, keep, options, instanced)
        if ok and held then covered = true end
    end
    return covered
end

local function handleCrossing(row, covered)
    if not row.walking or row.band ~= "contact" then return end
    local key = profile or "unknown"
    moving[key] = row.name .. " (" .. row.walking .. ")"
    local contact = profile and field(config, "CollisionFadeRatio") == 1
    crossings[key] = contact and (covered and "contact + mesh" or "contact only")
                  or (covered and "mesh only" or "no override")
end

local function nearby()
    local center = pawn:K2_GetActorLocation()
    local eye = player.PlayerCameraManager:GetCameraLocation()
    if distance2(center, eye) > 1000^2 then return end
    local forward = profile == "mount" and call(pawn, "GetActorForwardVector")
    if forward and (type(field(forward, "X")) ~= "number" or type(field(forward, "Y")) ~= "number") then
        forward = nil
    end
    if not crowd and elapsed >= nextQuery then
        nextQuery = elapsed + 0.50
        local name = classes[cursor]
        if not pcall(query) then
            queryState = "lookup failed"
            sources[name] = queryState
        end
    end
    if crowd then
        local last = math.min(crowd.index + 23, #crowd.list)
        for i=crowd.index,last do
            local actor = crowd.list[i]
            local ok, rank = pcall(candidate, actor, crowd.class, center, eye, forward)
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
            if crowd.name == walkers or (crowd.name == characters and not flowActor) then
                local closest = crowd.found[1] and crowd.found[1].actor
                if closest and closest ~= flowActor and not config then nextConfig = 0 end
                if closest or not call(flowActor, "IsValid") then flowActor = closest end
            end
            -- Retain the last complete result until the next is ready. This
            -- avoids flicker while spreading a busy street over several ticks.
            local fresh = {}
            for _, row in ipairs(crowd.found) do
                local record = near[row.actor] or {}
                -- A base NPC query may also return specialized actors.
                -- Retain the more specific classification and motion sample.
                if not record.name or record.name == characters or crowd.name == walkers then
                    record.class, record.name = crowd.class, crowd.name
                end
                record.rank, record.expires = row.rank, elapsed+3.5
                near[row.actor], fresh[row.actor] = record, true
            end
            for actor, record in pairs(near) do
                if record.class == crowd.class and not fresh[actor] then near[actor] = nil end
            end
            -- Bound the *combined* shortlist, including static and patrol NPCs.
            local ranked = {}
            for a,r in pairs(near) do ranked[#ranked+1] = {actor=a, rank=r.rank} end
            if #ranked > 24 then
                table.sort(ranked, function(a,b) return a.rank < b.rank end)
                for i=25,#ranked do near[ranked[i].actor] = nil end
            end
            crowd = nil
        end
    end
    if elapsed < nextParts then return true end
    nextParts = elapsed + 0.09
    local choice, keep = {}, {}
    for actor, record in pairs(near) do
        local ok, rank, band = pcall(candidate, actor, record.class, center, eye, forward, record)
        if ok and rank and record.expires > elapsed then
            record.rank = rank
            if band and (record.name ~= characters or record.walking or record.standing) then
                choice[#choice+1] = {actor=actor, rank=rank, name=record.name, band=band, walking=record.walking}
            end
        else near[actor] = nil end
    end
    table.sort(choice, function(a,b)
        local left = a.walking and a.band == "contact" or false
        local right = b.walking and b.band == "contact" or false
        if left ~= right then return left end
        return a.rank < b.rank
    end)
    if #choice == 0 then return restoreParts() end
    local options, kind = UE.EDitherByCameraOption, cls("USkinnedMeshComponent")
    local static, instanced = cls("UStaticMeshComponent"), cls("UInstancedStaticMeshComponent")
    local supported = options and options.ForceOff and options.ForceOn and options.FollowMesh
        and options.ForceOff ~= options.ForceOn and options.ForceOff ~= options.FollowMesh
    for i=1,math.min(8,#choice) do
        local row, covered = choice[i], false
        if supported and kind then
            local ok, held = pcall(parts, row, keep, kind, options)
            covered = ok and held
        end
        if supported and static and instanced then
            local ok, held = pcall(parts, row, keep, static, options, instanced)
            covered = covered or (ok and held)
        end
        handleCrossing(row, covered)
    end
    return restoreParts(keep)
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
        return suspend("paused")
    end
    local handoff = pc ~= player or w ~= lastWorld
    if handoff then
        player, lastWorld, lastFoot = pc, w, nil
        sources = {}
    end
    if handoff or world ~= w or current ~= pawn or cam ~= camera then
        assert(release())
        reason = assert(UE.ECameraIgnoreDitherReason.CameraDebugger)
        world, pawn, camera = w, current, cam
    end
    if elapsed >= nextCamera then
        nextCamera = elapsed + 0.25
        assert(camera:SetIgnoreDither(true, reason) ~= false)
    end
    stage = "solid requested"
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
    local before = stage
    if not pcall(tick, self, dt) then
        failed = true
        stage = cleanup() and "paused after error" or "restore failed, restart game"
    end
    status(failed or (before == "waiting" and stage == "solid requested"))
end

function Nav:OnUnInitialize(...)
    status(true)
    player, lastWorld, lastFoot = nil, nil, nil
    if not cleanup() then
        failed, stage = true, "restore failed, restart game"
        status(true)
    end
    return shutdown(self, ...)
end

return Nav
