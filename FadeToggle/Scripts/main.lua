-- Silver Palace Fade Toggle 0.1.1 preview. Game-thread only.
local function log(s) print("[FadeToggle] " .. tostring(s) .. "\n") end
local source=debug.getinfo(1,"S").source:gsub("^@",""):gsub("/","\\")
local dir=source:match("^(.*)\\[^\\]+\\[^\\]+$")
if not dir then log("disabled: unknown script location"); return end
-- Stop on a visibly different client build.
local function size(path)
    local f=io.open(path,"rb")
    if not f then return end
    local n=f:seek("end")
    f:close()
    return n
end
if size(dir.."\\..\\..\\..\\SilverPalaceClient-Win64-Shipping.exe")~=222477112 or
   size(dir.."\\..\\..\\UE4SS.dll")~=20713984 then
    log("disabled: check client or UE4SS version")
    return
end
local seen={}
local function once(s)
    if not seen[s] then seen[s]=true; log(s) end
end
local function valid(o) return o and o:IsValid() end
local function value(item)
    local ok,v=pcall(function() return item:get() end)
    if ok then return v end
    return item
end
local function finite(n)
    return type(n)=="number" and n==n and math.abs(n)<1e9
end
local function classLabel(obj)
    local ok,label=pcall(function() return obj:GetClass():GetFName():ToString() end)
    return ok and tostring(label):sub(1,90) or "unknown"
end
local function inheritedProperties(schema,visit)
    local seen={}
    for level=1,8 do
        if not schema then break end
        local ok,validType=pcall(function() return schema:IsValid() end)
        if ok and not validType then break end
        local found=false
        schema:ForEachProperty(function(p)
            local name=p:GetFName():ToString()
            if seen[name] then return end
            seen[name]=true
            if visit(p,name) then found=true;return true end
        end)
        if found then break end
        local got,parent=pcall(function() return schema:GetSuperStruct() end)
        if not got or parent==schema then break end
        schema=parent
    end
end

-- Refuse overlapping installs even if Camera+ was switched off in its menu.
-- UE4SS may also enable mods through mods.txt instead of enabled.txt.
for _,path in ipairs({"CenteredCamera\\Scripts\\main.lua","CenteredCamera\\enabled.txt",
                      "CameraUnlock\\enabled.txt"}) do
    if size(dir.."\\..\\"..path) then
        log("disabled: conflicting mod "..path)
        return
    end
end
local binding="F6"
local keyFile=io.open(dir.."\\Hotkey.txt","rb")
if keyFile then
    local text=keyFile:read(32) or ""
    keyFile:close()
    text=text:gsub("^\239\187\191","")
    local name=text:upper():match("^%s*(F%d%d?)%s*$")
    -- HUD Control v1.0 defaults to F7 for visibility and F8 for its menu.
    if name and name~="F7" and name~="F8" and (name:match("^F[1-9]$") or name:match("^F1[0-2]$")) then binding=name
    else log("invalid or reserved hotkey, using F6") end
end
local file=dir.."\\Censor.txt"
local function preference()
    local f,_,code=io.open(file,"rb")
    if not f then return "1",code==2 end
    local s=f:read(2)
    f:close()
    if s=="1" or s=="0" then return s,true end
    return "1",false
end
local censor,canSave=preference()
if not canSave then log("Censor.txt unreadable or invalid, using session settings only") end
local function save()
    if not canSave then return false end
    local _,safe=preference()
    if not safe then return false end
    -- Store one byte. Never truncate a file with unrecognized contents.
    local f=io.open(file,"r+b")
    if not f then
        f=io.open(file,"a+b")
        if not f then return false end
        if f:seek("end")~=0 then f:close();return false end
    end
    local written=f:write(censor)
    local closed=f:close()
    return written and closed and preference()==censor
end
local pc,system,pawnId,profile,riding
local closeUp={after=0}
local function status(n)
    if n==4 then once("restoration failed, restart the game") end
end
-- Camera dithering is a per-primitive option on this build. Resolve the names
-- through reflection. Never assume ordinal values or install a material override.
do
    local changed,blockedMeshes={},{}
    local enum,meshClass,nearby,refresh=nil,nil,{},0
    -- NPCCharacter is absent on this build. Probing that missing class
    -- repeatedly blocked the game thread. Use only confirmed actor types.
    local sources={"SceneNPCActor","HumanFlowActor","PatrolNPC"}
    local cursor,batch=1,nil
    local classes,reported={},{}
    local function engineType(name)
        if not valid(classes[name]) then classes[name]=StaticFindObject("/Script/Engine."..name) end
        assert(valid(classes[name]),"camera class missing "..name)
        return classes[name]
    end
    local function resolve()
        local e=StaticFindObject("/Script/Engine.EDitherByCameraOption")
        if not valid(e) then e=FindObject("Enum","EDitherByCameraOption") end
        if not valid(e) then return end
        local keys={}
        e:ForEachName(function(name,k)
            local key=name:ToString():match("([^:]+)$")
            if key and math.type(k)=="integer" and k>=0 and k<=255 then keys[key]=k end
        end)
        local a,b,c=keys.FollowMesh,keys.ForceOn,keys.ForceOff
        if not a or not b or not c or a==b or a==c or b==c then return end
        return keys
    end
    local function ownerOf(mesh)
        local owner=valid(mesh) and mesh:GetOwner()
        return valid(owner) and owner:GetAddress() or nil
    end
    local function release(entry)
        local m=entry.mesh
        if ownerOf(m)~=entry.owner or m:GetAddress()~=entry.id then return true end
        -- A changed value now belongs to the game or another mod.
        if m.DitherByCameraOption~=entry.applied then return true end
        m:SetDitherByCameraOption(entry.previous)
        return m.DitherByCameraOption==entry.previous
    end
    local held,cameraFailed
    local function namedType(p)
        local ok,k=pcall(function() return p:GetFullName():match("^(%a+Property)[ :]") end)
        if ok and k then return k end
        for _,kind in ipairs({"BoolProperty","EnumProperty","ByteProperty","FloatProperty","DoubleProperty"}) do
            if PropertyTypes and PropertyTypes[kind] and p:IsA(PropertyTypes[kind]) then return kind end
        end
        return "unknown"
    end
    local function cameraSignature(s)
        local fn=StaticFindObject("/Script/SPGameFramework.SPCameraGameSystem:SetIgnoreDither")
        if not valid(fn) or fn:GetFName():ToString()~="SetIgnoreDither" then
            fn=nil
            s:GetClass():ForEachFunction(function(f)
                if f:GetFName():ToString()=="SetIgnoreDither" then fn=f;return true end
            end)
        end
        if not fn then return nil,"missing SetIgnoreDither" end
        local signature={}
        fn:ForEachProperty(function(p)
            signature[#signature+1]={name=p:GetFName():ToString(),kind=namedType(p)}
        end)
        local switch,reason,description=nil,nil,{}
        for i,p in ipairs(signature) do
            description[i]=p.kind.." "..p.name
            local name=p.name:lower():gsub("_","")
            if p.kind=="BoolProperty" and name=="inignoredither" then switch=i end
            if (p.kind=="EnumProperty" or p.kind=="ByteProperty") and name:match("reason$") then reason=i end
        end
        local desc=table.concat(description,", ")
        if switch and #signature==1 then return {order=1},desc end
        if switch and reason and #signature==2 then
            local e=StaticFindObject("/Script/SPGameFramework.ECameraIgnoreDitherReason")
            if not valid(e) then e=FindObject("Enum","ECameraIgnoreDitherReason") end
            if not valid(e) or e:GetFName():ToString()~="ECameraIgnoreDitherReason" then return nil,desc end
            local key
            e:ForEachName(function(v,n)
                if v:ToString():match("([^:]+)$")=="CameraDebugger" and math.type(n)=="integer" and n>0 and n<256 then key=n end
            end)
            if key then return {order=switch,reason=key},desc end
        end
        return nil,desc
    end
    local function setIgnore(h,on)
        local s=h.obj
        if not h.reason then s:SetIgnoreDither(on)
        elseif h.order==1 then s:SetIgnoreDither(on,h.reason)
        else s:SetIgnoreDither(h.reason,on) end
    end
    local function undo(h)
        local o=h.obj
        if not valid(o) or o:GetAddress()~=h.id or classLabel(o)~=h.class then return end
        setIgnore(h,false)
    end
    local function releaseCamera()
        if not held then return end
        if pcall(undo,held) then
            held=nil
            log("close-up released camera")
            return
        end
        held.tries=(held.tries or 0)+1
        if held.tries>=3 then
            held=nil
            closeUp.failed=true
            status(4)
            once("close-up camera restore failed, restart before testing again")
        end
    end
    local function requestCamera()
        local spec,desc=cameraSignature(system)
        if not spec then
            cameraFailed=true
            once("close-up camera unsupported "..desc)
            return
        end
        -- Remember the receiver even if the request raises after taking effect.
        spec.obj,spec.id,spec.class=system,system:GetAddress(),"SPCameraGameSystem"
        held=spec
        setIgnore(spec,true)
        log("close-up camera requested SetIgnoreDither("..desc..")")
    end
    local function controlCamera(want)
        if held then
            if held.tries or not want or cameraFailed then releaseCamera() end
        elseif want and not cameraFailed then
            local ok,err=pcall(requestCamera)
            if not ok then
                cameraFailed=true
                once("close-up camera control skipped "..tostring(err):sub(1,130))
                releaseCamera()
            end
        end
    end
    -- Pedestrians have a camera collision fade separate from the renderer.
    -- Resolve the live manager directly. Do not follow untyped flow fields or
    -- retain borrowed structs, edit class defaults or touch movement settings.
    local flow,nextFlow,flowConflict=nil,0,false
    local flowClass,flowKind,contactConflict=nil,nil,false
    local function field(schema,key)
        local kind
        inheritedProperties(schema,function(p,name)
            if name==key then kind=namedType(p);return true end
        end)
        return kind
    end
    local function object(o)
        if not o then return end
        local ok,live=pcall(function() return o.IsValid and o:IsValid() end)
        if ok and live then return o end
    end
    local function inWorld(o,w)
        local id=w:GetAddress()
        local ok,game=pcall(function() return w.OwningGameInstance end)
        local instance=ok and object(game) and game:GetAddress()
        for i=1,6 do
            if not object(o) or not o.GetAddress then return false end
            if o:GetAddress()==id or o:GetAddress()==instance then return true end
            local got,world=pcall(function() return o:GetWorld() end)
            if got and object(world) then return world:GetAddress()==id end
            if not o.GetOuter then return false end
            o=o:GetOuter()
        end
        return false
    end
    local function flowConfig(data,kind)
        local cfg=data.NPCFlowConfig
        if kind=="WeakObjectProperty" and cfg and not object(cfg) and cfg.Get then cfg=cfg:Get() end
        if object(cfg) and classLabel(cfg)=="NPCFlowConfig" and
           not cfg:GetFName():ToString():match("^Default__") then return cfg end
    end
    local function sameConfig(h)
        return object(h.cfg) and h.cfg:GetAddress()==h.id and classLabel(h.cfg)=="NPCFlowConfig"
    end
    local function restoreFlow()
        if not flow then return end
        local h=flow
        local ok=pcall(function()
            if not sameConfig(h) then return end
            -- Each value has its own ownership check. A game-side change
            -- to one must never prevent restoration of the other.
            local function undoField(key,previous)
                if previous~=nil and h.cfg[key]==1 then
                    h.cfg[key]=previous
                    assert(h.cfg[key]==previous,"pedestrian restore rejected "..key)
                    log("close-up restored "..key)
                end
            end
            local contactOk=pcall(undoField,"CollisionFadeRatio",h.ratio)
            undoField("CameraHideCheckRadius",h.saved)
            assert(contactOk)
        end)
        if ok then flow,nextFlow=nil,0;return end
        h.tries=(h.tries or 0)+1
        if h.tries>=3 then
            flow=nil
            closeUp.failed=true
            status(4)
            once("close-up pedestrian restore failed, restart before testing again")
        end
    end
    local function adjustContact(h)
        local cfg=h.cfg
        local prop=field(cfg:GetClass(),"CollisionFadeRatio")
        if prop~="FloatProperty" and prop~="DoubleProperty" then
            once("close-up CollisionFadeRatio unsupported "..tostring(prop));return
        end
        local old=cfg.CollisionFadeRatio
        if not finite(old) or old<0 or old>1 then
            once("close-up CollisionFadeRatio outside normalized range");return
        end
        if old==1 then once("close-up CollisionFadeRatio already 1");return end
        -- Trial: full opacity during a pedestrian/player overlap. No changes
        -- to collision itself, detour ranges, visibility budgets or despawn.
        h.ratio=old
        cfg.CollisionFadeRatio=1
        assert(cfg.CollisionFadeRatio==1,"pedestrian contact value rejected")
        log(("close-up CollisionFadeRatio %.4f -> 1"):format(old))
    end
    local function tryFlow(w,onFoot)
        -- Only this manager owned the live config in V6.16.3. Never scan
        -- the two unrelated weak manager references or cache a live world.
        local name="NPCFlowManager"
        if flowClass==false then return end
        if not object(flowClass) then
            flowClass=false
            local cls=FindObject("Class",name)
            if not object(cls) or cls:GetFName():ToString()~=name or not cls.ForEachProperty then
                once("close-up pedestrian class unavailable "..name);return
            end
            flowKind=field(cls,"NPCFlowConfig")
            once("close-up "..name.." NPCFlowConfig="..tostring(flowKind))
            if flowKind~="ObjectProperty" and flowKind~="WeakObjectProperty" and flowKind~="ObjectPtrProperty" then return end
            flowClass=cls
        end
        local data=object(FindFirstOf(name))
        if not data or classLabel(data)~=name or data:GetFName():ToString():match("^Default__") or
           not inWorld(data,w) then once("close-up "..name.." outside active world or unavailable");return end
        local cfg=flowConfig(data,flowKind)
        if not cfg then once("close-up pedestrian config unavailable on "..name);return end
        local prop=field(cfg:GetClass(),"CameraHideCheckRadius")
        if prop~="FloatProperty" and prop~="DoubleProperty" then
            once("close-up pedestrian camera field unsupported "..tostring(prop));return
        end
        local old=cfg.CameraHideCheckRadius
        if not finite(old) or old<=1 or old>1000 then
            once("close-up pedestrian radius outside expected range");return
        end
        flow={data=data,kind=flowKind,cfg=cfg,id=cfg:GetAddress(),world=w:GetAddress(),saved=old,onFoot=onFoot}
        cfg.CameraHideCheckRadius=1
        assert(cfg.CameraHideCheckRadius==1,"pedestrian camera radius rejected")
        log(("close-up %s CameraHideCheckRadius %.2f -> 1"):format(name,old))
        if onFoot and not contactConflict then
            local ok,err=pcall(adjustContact,flow)
            if not ok then
                contactConflict=true
                once("close-up contact control skipped "..tostring(err):sub(1,100))
                restoreFlow()
            end
        end
    end
    local function controlFlow(now,w,onFoot)
        if flow then
            local h=flow
            if not w or h.tries or h.onFoot~=onFoot or h.world~=w:GetAddress() or not sameConfig(h) or not object(h.data) then
                restoreFlow();return
            end
            local cfg=flowConfig(h.data,h.kind)
            if not cfg or cfg:GetAddress()~=h.id then restoreFlow();return end
            if h.ratio~=nil and cfg.CollisionFadeRatio~=1 then
                h.ratio,contactConflict=nil,true
                once("close-up pedestrian contact changed elsewhere, leaving it alone")
            end
            if cfg.CameraHideCheckRadius~=1 then
                flowConflict=true
                restoreFlow()
                once("close-up pedestrian radius changed elsewhere, leaving it alone")
            end
            return
        end
        if not w or flowConflict or now<nextFlow then return end
        if (closeUp.search or 0)>=4 then return end
        nextFlow=now+5
        tryFlow(w,onFoot)
        if not flow then once("close-up pedestrian config unavailable, using camera and meshes") end
    end
    local function restore(keep)
        if not keep then
            closeUp.counts=nil
            restoreFlow()
            releaseCamera()
        end
        local count=0
        for id,entry in pairs(changed) do
            if not keep or not keep[id] then
                local ok,done=pcall(release,entry)
                if ok and done then
                    changed[id]=nil
                    count=count+1
                else
                    entry.tries=(entry.tries or 0)+1
                    if entry.tries>=3 then
                        changed[id]=nil
                        closeUp.failed=true
                        status(4)
                        once("close-up restore failed, restart before testing again")
                    end
                end
            end
        end
        closeUp.retry=not keep and (next(changed)~=nil or held~=nil or flow~=nil)
        if count>0 and not keep then log("close-up released meshes="..count) end
    end
    local function distance(a,b)
        if not a or not b or not finite(a.X) or not finite(a.Y) or not finite(a.Z) or
           not finite(b.X) or not finite(b.Y) or not finite(b.Z) then return math.huge end
        return (a.X-b.X)^2+(a.Y-b.Y)^2+(a.Z-b.Z)^2
    end
    -- Distance to the finite camera arm. Many pedestrian origins are at
    -- ground level, so allow vertical room for the actor's upper body.
    local function onArm(p,eye,focus)
        if not focus then return false end
        local n=distance(eye,focus)
        if n<1 or n>1000^2 or distance(eye,p)>1100^2 then return false end
        local x,y,z=focus.X-eye.X,focus.Y-eye.Y,focus.Z-eye.Z
        local a,b,c=p.X-eye.X,p.Y-eye.Y,p.Z-eye.Z
        local t=(a*x+b*y+c*z)/n
        return t>=0 and t<=1 and (a-t*x)^2+(b-t*y)^2<=85^2 and math.abs(c-t*z)<=145
    end
    -- One named class per search. Process large returns in slices on
    -- subsequent ticks and keep using the previous candidates meanwhile.
    local function query(pawn,name)
        local cls=classes[name]
        if cls==false then return end
        if not valid(cls) then
            classes[name]=false
            cls=FindObject("Class",name)
            if not valid(cls) or cls:GetFName():ToString()~=name then
                once("close-up NPC class unavailable "..name);return
            end
            classes[name]=cls
        end
        local gs=StaticFindObject("/Script/Engine.Default__GameplayStatics")
        if not valid(gs) then once("close-up NPC query unavailable");return end
        local list={}
        closeUp.search=0
        gs:GetAllActorsOfClass(pawn,cls,list)
        if #list>512 then once("close-up NPC population limit "..name);return end
        if not reported[name] then
            reported[name]=true
            log("close-up NPC class="..name.." first count="..#list)
        end
        -- A parameter wrapper can borrow storage from this call. Only
        -- carry resolved actor handles into a later batch, rechecking each.
        for i=1,#list do list[i]=value(list[i]) or false end
        return cls,list
    end
    local function candidate(b,a)
        if not valid(a) or a.bHidden~=false then return end
        local id=a:GetAddress()
        if id==pawnId or b.ids[id] or not a:IsA(b.cls) then return end
        local p=a:K2_GetActorLocation()
        local d=distance(b.eye,p)
        if d<=1600^2 then
            b.ids[id]=true
            b.found[#b.found+1]={actor=a,cls=b.cls,name=b.name,id=id,
                d=b.contact and distance(b.contact,p)<=110^2 and d-2*1600^2 or
                  onArm(p,b.eye,b.focus) and d-1600^2 or d}
        end
    end
    local function slice()
        local b=batch
        local last=math.min(b.at+23,#b.list)
        for i=b.at,last do
            local ok=pcall(candidate,b,b.list[i])
            if not ok then once("close-up skipped unreadable NPC in "..b.name) end
        end
        b.at=last+1
        if last<#b.list then return end
        batch=nil
        for _,old in ipairs(nearby) do
            if old.name~=b.name and not b.ids[old.id] then b.found[#b.found+1]=old end
        end
        table.sort(b.found,function(a,c)return a.d<c.d end)
        while #b.found>24 do b.found[#b.found]=nil end
        nearby=b.found
    end
    local function gather(pawn,eye,focus,contact,now)
        if batch then slice();return end
        local name=sources[cursor]
        cursor=cursor%#sources+1
        local begin=os.clock()
        local ok,cls,list=pcall(query,pawn,name)
        local elapsed=(os.clock()-begin)*1000
        if closeUp.search then closeUp.search=elapsed end
        if elapsed>=4 then closeUp.slowSource=name end
        -- Keep approximately the old per-class cadence with three sources.
        refresh=now+(elapsed>=4 and 1.25 or 0.40)
        if elapsed>=4 then once(("close-up slow NPC lookup %s %.1f ms"):format(name,elapsed)) end
        if not ok then once("close-up NPC query failed "..name.." "..tostring(cls):sub(1,100)) end
        local function point(p) if p then return {X=p.X,Y=p.Y,Z=p.Z} end end
        batch={name=name,cls=cls,list=list or {},at=1,eye=point(eye),focus=point(focus),contact=point(contact),ids={},found={}}
        slice()
    end
    local function eligible(a,world)
        if not valid(a) or a.bHidden~=false or a:GetAddress()==pawnId then return end
        local w=a:GetWorld()
        if not valid(w) or w:GetAddress()~=world then return end
        if a:IsA(engineType("Pawn")) and a:IsPlayerControlled()~=false then return end
        return true
    end
    local function nearbyNpc(item,eye,focus,contact,world)
        local a=item.actor
        if not valid(a) or a:GetAddress()~=item.id or not valid(item.cls) or not a:IsA(item.cls) then return end
        local p=a:K2_GetActorLocation()
        local between=onArm(p,eye,focus)
        -- Continue to cover the pedestrian as they cross the player and
        -- leave the finite arm, even if the camera is zoomed far out.
        local overlap=contact and distance(contact,p)<=110^2
        if not overlap and not between and distance(eye,p)>320^2 then return end
        if eligible(a,world) then return overlap and 1 or between and 2 or 3,between end
    end
    local function collect(actor,kind,keep,stats)
        local id=actor:GetAddress()
        local parts=actor:K2_GetComponentsByClass(meshClass)
        if type(parts)~="table" or #parts>96 then return end
        for _,item in pairs(parts) do
            local mesh=value(item)
            if ownerOf(mesh)==id and mesh.bVisible~=false and mesh.bHiddenInGame==false and mesh.bOwnerNoSee==false and
               (mesh:IsA(engineType("SkinnedMeshComponent")) or
                (mesh:IsA(engineType("StaticMeshComponent")) and
                 not mesh:IsA(engineType("InstancedStaticMeshComponent")))) then
                local key=mesh:GetAddress()
                local old=mesh.DitherByCameraOption
                local entry=changed[key]
                if entry and (entry.owner~=id or old~=entry.applied) then
                    changed[key]=nil
                    blockedMeshes[key]=true
                    once("close-up mesh changed elsewhere, leaving it alone")
                end
                if not blockedMeshes[key] and (old==enum.FollowMesh or old==enum.ForceOn or old==enum.ForceOff) then
                    if old~=enum.ForceOff and not mesh.SetDitherByCameraOption then
                        blockedMeshes[key]=true
                        once("close-up setter missing on "..classLabel(mesh))
                    elseif old~=enum.ForceOff then
                        -- Record ownership before the call in case the setter throws.
                        changed[key]={mesh=mesh,owner=id,id=key,previous=old,applied=enum.ForceOff}
                        mesh:SetDitherByCameraOption(enum.ForceOff)
                        if mesh.DitherByCameraOption~=enum.ForceOff then
                            blockedMeshes[key]=true
                            once("close-up setter rejected on "..classLabel(mesh))
                        end
                    end
                    if not blockedMeshes[key] then
                        stats[kind]=stats[kind]+1
                        if changed[key] then keep[key]=true;stats.owned=stats.owned+1 end
                    end
                end
            end
        end
    end
    -- An optional actor may despawn or reject a call. Restore any partial
    -- changes through the normal owner checks without disabling the switch.
    local function collectOptional(a,kind,keep,stats)
        local ok,err=pcall(collect,a,kind,keep,stats)
        if not ok then once("close-up "..kind.." skipped "..tostring(err):sub(1,100)) end
    end
    local function actorWorld(actor)
        local world=actor:GetWorld()
        if valid(world) then return world:GetAddress() end
    end
    -- A mounted controller owns the mount. Only consider a separate rider
    -- if it was our own last on-foot pawn and is still attached to this mount.
    local function attachedRider(pawn,eye)
        local a=closeUp.foot
        if not valid(a) or a:GetAddress()==pawnId or a.bHidden~=false or
           distance(eye,a:K2_GetActorLocation())>450^2 then return end
        local parent=a:GetAttachParentActor()
        if not valid(parent) or parent:GetAddress()~=pawnId then return end
        local controller=a:GetController()
        if valid(controller) and controller:GetAddress()~=pc:GetAddress() then return end
        local world=actorWorld(pawn)
        if world and actorWorld(a)==world then return a end
    end
    local function update(now,pawn,manager)
        if not enum and now>=(closeUp.nextEnum or 0) then
            closeUp.nextEnum=now+3
            enum=resolve()
        end
        if not valid(meshClass) then meshClass=StaticFindObject("/Script/Engine.MeshComponent") end
        local useMeshes=enum and valid(meshClass)
        if not useMeshes then once("close-up camera enum or mesh class missing") end
        local eye=manager:GetCameraLocation()
        local keep,stats={},{owned=0,player=0,rider=0,npc=0}
        local pos=pawn:K2_GetActorLocation()
        if distance(eye,pos)>1000^2 then closeUp.clear();return end
        local onFoot=profile=="foot"
        local contact=onFoot and pos or nil
        if useMeshes and distance(eye,pos)<=450^2 then
            if pawn.bHidden~=true then collect(pawn,"player",keep,stats) end
            if riding then
                local ok,rider=pcall(attachedRider,pawn,eye)
                if ok and rider then collectOptional(rider,"rider",keep,stats) end
            end
        end
        closeUp.search=nil
        if now>=refresh or batch then gather(pawn,eye,pos,contact,now) end
        local w=object(pawn:GetWorld())
        if w and useMeshes then
            local selected={{},{},{}}
            local world=w:GetAddress()
            for _,item in ipairs(nearby) do
                local ok,rank=pcall(nearbyNpc,item,eye,pos,contact,world)
                if ok and rank then table.insert(selected[rank],item.actor) end
            end
            local count=0
            for _,group in ipairs(selected) do
                for _,a in ipairs(group) do
                    if count>=8 then break end
                    count=count+1
                    collectOptional(a,"npc",keep,stats)
                end
            end
        end
        restore(keep)
        controlCamera(not closeUp.failed)
        local ok,err=pcall(controlFlow,now,held and not held.tries and w or nil,onFoot)
        if not ok then
            flowConflict=true
            restoreFlow()
            once("pedestrian control skipped "..tostring(err):sub(1,120))
        end
    end
    function closeUp.clear()
        if held or flow or next(changed) then restore() end
        if closeUp.actor then
            nearby,blockedMeshes={},{}
            refresh,cursor,batch=0,1,nil
            closeUp.actor,closeUp.after=nil,0
        end
    end
    function closeUp.apply(now,pawn,manager,view)
        local v,m=view:GetAddress(),manager:GetAddress()
        if closeUp.actor~=pawnId or closeUp.view~=v or closeUp.manager~=m or
           closeUp.profile~=profile or (held and held.id~=system:GetAddress()) then
            closeUp.clear()
            if closeUp.retry or closeUp.failed then return end
            if classLabel(manager)~="SPPlayerCameraManager" or classLabel(system)~="SPCameraGameSystem" or
               (v~=pawnId and classLabel(view)~="SPCameraManagerProxyActor") then return end
            closeUp.actor,closeUp.view,closeUp.manager,closeUp.profile=pawnId,v,m,profile
        end
        if now<closeUp.after then
            if batch then slice() end
            return
        end
        closeUp.after=now+0.16
        update(now,pawn,manager)
    end
end

-- Classify the local camera from the same three collections as Camera+.
-- Read entries only on a change of pawn or while waiting for initialization.
local proxy,owner,nextProbe,nextPC,nextSystem=nil,nil,0,0,0
local function identify(pawn)
    local cls=StaticFindObject("/Script/SPGameFramework.SPCameraProxyComponent")
    if not valid(cls) then return end
    local items=pawn:K2_GetComponentsByClass(cls)
    if type(items)~="table" then return end
    local component
    for _,v in pairs(items) do
        local c=value(v)
        if valid(c) then component=c;break end
    end
    if not component or not valid(component.CameraEntryPointData) then return end
    local n=0
    local function count(records)
        if not records or #records>87 then return false end
        records:ForEach(function(_,v)
            local item=value(v)
            local p,d=item:GetPropertyAddress(),item:GetStructAddress()
            if not p or not d or p==0 or d==0 then n=88;return true end
            n=n+1
            if n>87 then return true end
        end)
        return n<=87
    end
    if not count(component.CameraEntryPointData.EPConfigs) or not count(component.EntryPointConfigMap)
        or not count(system.EntryPointConfigMap) then return end
    if n==67 then return "mount",component end
    if n==85 or n==87 then return "foot",component end
end
local function gameplayView()
    local module=system.CoreModule
    local b=module and module.OriginCameraBoneInfo
    if not b or not b.SocketOffset then return false end
    local y,z,len=b.SocketOffset.Y,b.SocketOffset.Z,b.SpringArmLength
    if not finite(y) or not finite(z) or not finite(len) then return false end
    if math.abs(y)<=3 and z>=34 and z<=46 then return false end
    if math.abs(len-200)<=3 and math.abs(y-75)<=3 and math.abs(z+10)<=2 then return false end
    return true
end
local hotkey
local function frame()
    if closeUp.retry then closeUp.clear();return end
    if closeUp.failed then closeUp.clear();return end
    local now=os.clock()
    if not valid(pc) and now>=nextPC then
        nextPC=now+0.5
        pc=FindFirstOf("SPPlayerController")
    end
    if not valid(pc) or pc.bCinematicMode==true or pc.bShowMouseCursor==true or not pc:IsLocalController() then
        closeUp.clear();return
    end
    local pawn=pc.Pawn
    if not valid(pawn) or not pawn:IsLocallyControlled() then closeUp.clear();return end
    if not hotkey then hotkey={KeyName=FName(binding)} end
    if pc:WasInputKeyJustPressed(hotkey) then
        censor=censor=="1" and "0" or "1"
        local ok,saved=pcall(save)
        log("Censor "..(censor=="1" and "on" or "off")..(ok and saved and " (saved)" or " (session only)"))
    end
    if censor=="1" then closeUp.clear();return end
    if not valid(system) and now>=nextSystem then
        nextSystem=now+0.5
        system=FindFirstOf("SPCameraGameSystem")
    end
    local view,manager=pc:GetViewTarget(),pc.PlayerCameraManager
    if not valid(view) or not valid(manager) or not valid(system) or not gameplayView() then
        closeUp.clear();return
    end
    local id,sid=pawn:GetAddress(),system:GetAddress()
    if pawnId~=id or owner~=sid then
        closeUp.clear()
        if closeUp.retry or closeUp.failed then return end
        pawnId,owner,profile,nextProbe=id,sid,nil,0
    end
    if not profile or not valid(proxy) then
        closeUp.clear()
        if closeUp.retry or closeUp.failed or now<nextProbe then return end
        nextProbe=now+0.5
        profile,proxy=identify(pawn)
        if not profile then once("waiting for a recognized camera profile");return end
        riding=profile=="mount"
        once("recognized "..profile.." camera")
    end
    if not riding then closeUp.foot=pawn end
    closeUp.apply(now,pawn,manager,view)
end
local failures=0
local function tick()
    local ok,err=pcall(frame)
    if ok then failures=0;return end
    pcall(closeUp.clear)
    failures=failures+1
    once("paused: "..tostring(err):sub(1,140))
    if failures>=5 then
        closeUp.failed=true
        once("disabled after repeated errors")
    end
end
local ok,handle=pcall(LoopInGameThreadAfterFrames,1,tick)
if ok then
    log("0.1.1 preview, "..binding..", Censor "..(censor=="1" and "on" or "off"))
else
    log("disabled: game thread unavailable "..tostring(handle))
end
