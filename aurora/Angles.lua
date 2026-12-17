-- Extension of the pinned 0.2.2 entry. Runs after its validated gameplay tick.
-- Only this module owns angle settings. No camera objects or nested map values
-- are shared with the navigation dependency or retained as raw struct handles.
return function(api,menu)
    local field,call=api.field,api.call
    local tag="DragoHorse_CensorAngles"
    local settings,report=tag..".txt","DragoHorse_AnglesStatus.txt"
    local function preset(mode,low,high)
        return {mode=mode,low=low,high=high}
    end
    local standard=preset("default",35,60)
    local lower=preset("lower",65,60)
    local custom=preset("custom",65,60)
    local active,draft,index=standard,nil,1
    local keys,held,observations,access={},{},{},{}
    local clock,recordAt,sampleAt,scanAt=0,0,0,0
    local owner,journal=nil,{}
    local initialized,fault,loaded=false,false,false
    local route,storage,screen,keyboard="waiting","waiting","closed","waiting"
    local readout,detail,measured,lastReport="waiting","waiting","waiting"
    local opens,applies=0,0
    local function finite(n) return type(n)=="number" and n==n and math.abs(n)<100000 end
    local function num(n) return finite(n) and ("%.1f"):format(n) or "?" end
    local function angle(r)
        local p=field(r,"Pitch")
        if finite(p) then p=(p+180)%360-180;if math.abs(p)<=90 then return p end end
    end
    local function key(pc,name)
        if not keys[name] then
            local k=field(field(UE,"EKeys"),name)
            if not k then
                local ok,v=pcall(function()
                    local a=UE.FKey()
                    a.KeyName=name
                    return a
                end)
                if ok then k=v end
            end
            if not k then return end
            keys[name]=k
        end
        return call(pc,"IsInputKeyDown",keys[name])
    end
    local function pressed(pc,name)
        local was,down=held[name],key(pc,name)
        held[name]=down
        if name=="F9" then keyboard=type(down)=="boolean" and "readable" or "unavailable" end
        return was==false and down==true
    end
    local function readFile()
        return _SP.LoadManager:LoadFileToString(settings,tag,_SP.PathUtil.DirectoryType.Saved)
    end
    local function load()
        loaded=true
        local ok,s=pcall(readFile)
        storage=ok and "default" or "read unavailable"
        if not ok or not s or s=="" then return end
        storage="ignored invalid setting"
        if type(s)~="string" or #s>64 then return end
        local mode,low,high=s:match("^v1 (%a+) (%d%d) (%d%d)%s*$")
        if not mode then return end
        low,high=low+0,high+0
        if low<35 or low>89 or high<60 or high>89 then return end
        if mode=="default" and low==35 and high==60 then active=standard
        elseif mode=="lower" and low==65 and high==60 then active=lower
        elseif mode=="custom" then custom=preset(mode,low,high);active=custom
        else return end
        storage="loaded"
    end
    local function save()
        local value=("v1 %s %d %d"):format(active.mode,active.low,active.high)
        local ok,saved=pcall(api.write,settings,value)
        local success,check=pcall(readFile)
        storage=ok and saved and success and check==value and "saved" or "save unconfirmed"
    end
    local function status(force)
        if not force and clock<recordAt then return end
        recordAt=clock+2
        local out={"Censor Toggle Aurora 0.3.0 preview 1",
            ("preset=%s requested=%d/%d storage=%s"):format(active.mode,active.low,active.high,storage),
            ("F9=%s menu=%s host=%s opens=%d applies=%d"):format(keyboard,draft and "open" or "closed",screen,opens,applies),
            "view="..route,"limits="..readout,"player presets="..detail,
            "foot maps="..(access.foot or "waiting"),"mount maps="..(access.mount or "waiting"),
            "latest="..measured,"adjustments="..#journal}
        for _,id in ipairs({"foot","mount"}) do
            for _,mode in ipairs({"default","lower","custom"}) do
                local label=id.." "..mode
                local s=observations[label]
                if s then out[#out+1]=label.." observed pitch="..num(s.lo).." to "..num(s.hi)
                    .." control="..num(s.a).." to "..num(s.b) end
            end
        end
        local text=table.concat(out,"\n")
        if lastReport~=text then
            local ok,written=pcall(api.write,report,text)
            if ok and written then lastReport=text end
        end
    end
    local function sample(o)
        local p=angle(call(o.manager,"GetCameraRotation"))
        local c=angle(call(o.pc,"GetControlRotation"))
        local label=o.mode.." "..active.mode
        local s=observations[label] or {}
        observations[label]=s
        if p then s.lo=math.min(s.lo or p,p);s.hi=math.max(s.hi or p,p) end
        if c then s.a=math.min(s.a or c,c);s.b=math.max(s.b or c,c) end
        measured=label.." pitch="..num(p).." control="..num(c)
    end
    local function alive(v) return call(v,"IsValid")==true end
    local function same(a,b) return finite(a) and finite(b) and math.abs(a-b)<.001 end
    local function axis(obj)
        if finite(field(obj,"X")) then return "X","Y" end
        if finite(field(obj,"Min")) then return "Min","Max" end
        return "MinPitch","MaxPitch"
    end
    local function usable(lo,hi)
        return finite(lo) and finite(hi) and lo>=-90 and lo<=-10 and hi>=10 and hi<=90
    end

    -- Each resolver reacquires the live field even for verification and undo.
    -- A temporary Lua copy passing its own readback is not a successful write.
    local function undo(row)
        local obj=row.get()
        if not obj or not same(field(obj,row.key),row.wrote) then return true end
        obj[row.key]=row.old
        return same(field(row.get(),row.key),row.old)
    end
    local function release()
        for i=#journal,1,-1 do
            local ok,restored=pcall(undo,journal[i])
            if ok and restored then table.remove(journal,i) end
        end
        return #journal==0
    end
    local function put(get,k,old,value)
        if same(old,value) then return end
        assert(same(field(get(),k),old))
        journal[#journal+1]={get=get,key=k,old=old,wrote=value}
        get()[k]=value
        assert(same(field(get(),k),value))
    end
    local function extend(get,a,b)
        local obj=get()
        local lo,hi=field(obj,a),field(obj,b)
        if not usable(lo,hi) then return "unavailable" end
        if active.mode~="default" then
            if active.mode=="custom" then put(get,a,lo,math.min(lo,-active.high)) end
            put(get,b,hi,math.max(hi,active.low))
        end
        return num(lo).."/"..num(hi).." -> "..num(field(get(),a)).."/"..num(field(get(),b))
    end
    local function proxy(pawn)
        local p=field(pawn,"CameraProxyComponent")
        if not p then
            local kind=api.cls("USPCameraProxyComponent")
            if kind then p=call(pawn,"GetComponentByClass",kind) end
        end
        if alive(p) and call(p,"GetOwner")==pawn then return p end
    end
    local function entry(p,k)
        if not alive(p) then return end
        local cfg=call(field(p,"EntryPointConfigMap"),"FindRef",k)
        return field(cfg,"EPConfig_V2") or cfg
    end
    local function shot(cfg,name)
        local zoom=field(cfg,"ZoomCfg")
        if field(zoom,"bZoomEnabled")~=true then return end
        local obj=field(name=="DefaultCamera" and cfg or zoom,name)
        local n=field(obj,"SpringLength")
        if finite(n) and n>0 and n<=5000 then return field(obj,"PitchLimit") end
    end
    -- Sample availability once per profile. No value returned by an iterator
    -- escapes the loop. Never change a shared camera asset or the system map.
    local function catalogue(map)
        local n=api.size(map,true)
        if not finite(n) or n<0 or n>96 then return "?" end
        if n==0 then return "empty" end
        local count,zoom,pitch=0,0,0
        for _,value in pairs(map) do
            count=count+1
            local cfg=field(value,"EPConfig_V2") or value
            if field(cfg,"ZoomCfg") then zoom=zoom+1 end
            if shot(cfg,"DefaultCamera") then pitch=pitch+1 end
            if count>=n then break end
        end
        return ("%d/%d zoom=%d pitch=%d"):format(count,n,zoom,pitch)
    end
    local function summary(map)
        local ok,s=pcall(catalogue,map)
        return ok and s or "opaque"
    end
    -- Only a named exploration entry on this pawn is eligible. Opaque structs,
    -- asset defaults, global maps and anonymous rows are diagnostic only.
    local function presets(o)
        local p=proxy(o.pawn)
        local map=field(p,"EntryPointConfigMap")
        local list=call(map,"Keys")
        local n=api.size(list)
        if not finite(n) or n<1 or n>96 or n~=api.size(map,true) then return "not exposed" end
        local named,visible=0,0
        for i=1,n do
            local k=api.item(list,i)
            if type(k)=="string" or type(k)=="number" then
                local cfg=entry(p,k)
                if shot(cfg,"DefaultCamera") then
                    visible=visible+1
                    local name=type(k)=="string" and k:lower() or ""
                    if (name=="explore" or name=="exploration" or name=="spexplorecamerastateentrypointconfigstruct")
                        and shot(cfg,"MidCamera") and shot(cfg,"CloseCamera") then
                        named=named+1
                        for _,id in ipairs({"DefaultCamera","MidCamera","CloseCamera"}) do
                            local function resolve()
                                if not alive(o.pawn) or proxy(o.pawn)~=p then return end
                                return shot(entry(p,k),id)
                            end
                            extend(resolve,axis(resolve()))
                        end
                    end
                end
            end
        end
        return ("%d keys, %d visible, %d named"):format(n,visible,named)
    end
    local function inspect(o)
        local function manager() if alive(o.manager) then return o.manager end end
        local core=field(o.cam,"CoreModule")
        local function bone()
            if o.cam~=_SP.CameraSystem or field(o.cam,"CoreModule")~=core then return end
            local origin=field(core,"OriginCameraBoneInfo")
            return field(origin,"PitchLimit")
        end
        if not access[o.mode] then
            local p=proxy(o.pawn) or field(o.pawn,"CameraProxyComponent")
            access[o.mode]="asset "..summary(field(field(p,"CameraEntryPointData"),"EPConfigs"))
                .." player "..summary(field(p,"EntryPointConfigMap")).." system "..summary(field(o.cam,"EntryPointConfigMap"))
        end
        readout="manager "..extend(manager,"ViewPitchMin","ViewPitchMax")
        readout=readout.." bone "..extend(bone,axis(bone()))
        detail="checking"
        -- A missing map binding should not invalidate an independent manager
        -- adjustment. An interrupted map write still needs a full rollback.
        local before=#journal
        local ok,why=pcall(presets,o)
        detail=ok and why or "map API rejected"
        assert(ok or before==#journal)
    end
    local function retained()
        for _,row in ipairs(journal) do
            if not same(field(row.get(),row.key),row.wrote) then return false end
        end
        return true
    end
    local function pause(why)
        route=why
        if not release() then
            fault=true;route="restore failed, restart game"
        end
        owner=nil
    end
    local function angles(pc,pawn,cam,profile)
        local manager=field(pc,"PlayerCameraManager")
        local target=call(pc,"GetViewTarget")
        local direct=target==pawn
        if not (profile=="foot" or profile=="mount") then return pause("unknown profile") end
        if not alive(manager) then return pause("no camera manager") end
        if not alive(target) then return pause("no view target") end
        if not direct and (not owner or owner.target~=target) and api.className(target)~="SPCameraManagerProxyActor" then
            return pause("other view target")
        end
        if call(pc,"IsLocalController")~=true or call(pawn,"IsLocallyControlled")==false
            or field(pc,"Pawn")~=pawn or call(pawn,"GetWorld")~=api.world() then
            return pause("unconfirmed local view")
        end
        local fov=call(manager,"GetFOVAngle")
        if not finite(fov) or fov<70 or fov>105 or call(pawn,"IsAiming")==true then
            return pause("special view")
        end
        if not owner or owner.manager~=manager or owner.target~=target or owner.pawn~=pawn or
            owner.pc~=pc or owner.cam~=cam or owner.mode~=profile or owner.setting~=active then
            pause("switching")
            if fault then return end
            owner={manager=manager,target=target,pc=pc,pawn=pawn,cam=cam,mode=profile,setting=active}
            scanAt,sampleAt=clock+.35,clock+.1
        end
        route=profile..(direct and " pawn" or " proxy")
        if clock>=scanAt and not owner.done then
            owner.done=true
            if not pcall(inspect,owner) then
                readout="write or probe rejected"
                if not release() then return pause("restore failed") end
                owner.blocked=true
            end
        end
        if clock>=sampleAt then
            sampleAt=clock+.125
            if not retained() then
                if not release() then return pause("restore failed") end
                owner.blocked=true
                readout="game changed a limit, backed off"
            end
            if owner.done then sample(owner) end
        end
    end
    local uiPC,uiPawn,uiWorld
    local function close()
        draft,uiPC,uiPawn,uiWorld=nil,nil,nil,nil
        menu.close()
    end
    local function refresh()
        local note="Adjust a limit, then press Apply."
        if draft==active then
            if storage=="save unconfirmed" then note="Save unconfirmed. Check after restarting."
            elseif active.mode=="default" then note="Fading stays off with the original camera limits."
            elseif owner and owner.blocked then note="The game rejected or replaced an angle limit."
            elseif #journal>0 then note="Limit read back. Try tilting the camera."
            else note="No narrower limit found yet." end
        end
        menu.refresh(draft,index,note)
    end
    local function handle(action,n)
        if action=="close" then close();return end
        if action=="apply" then
            if draft~=active then
                pause("applying")
                if fault then close();return end
                active=draft
                if active.mode=="custom" then
                    custom=active
                    observations["foot custom"],observations["mount custom"]=nil,nil
                end
            end
            applies=applies+1
            save()
            close()
            return
        end
        if action=="up" or action=="down" then
            index=(index+(action=="down" and 0 or 1))%3+1
        elseif action=="left" or action=="right" then
            if index==1 then
                local pos=({default=1,lower=2,custom=3})[draft.mode]
                draft=({standard,lower,custom})[(pos+(action=="right" and 0 or 1))%3+1]
            else
                action=(index==2 and "low" or "high")..(action=="right" and "+" or "-")
            end
        end
        if action=="default" or action=="lower" or action=="custom" then
            draft=({default=standard,lower=lower,custom=custom})[action]
            index=1
        elseif action:match("^low") or action:match("^high") then
            local low=action:sub(1,3)=="low"
            index=low and 2 or 3
            local value=n or (low and draft.low or draft.high)+(action:sub(-1)=="+" and 1 or -1)
            value=math.max(low and 35 or 60,math.min(89,value))
            draft=preset("custom",low and value or draft.low,low and draft.high or value)
        end
        refresh()
    end
    local actions={Up="up",Down="down",Left="left",Right="right",End="apply"}
    local function controls(pc)
        if pressed(pc,"F9") then
            if draft then close();return end
            screen=menu.open()
            if not menu.ready() then close();return end
            opens=opens+1
            uiPC,uiPawn,uiWorld=pc,pc.Pawn,_SP.GetWorld()
            draft,index=active,1
            for name in pairs(actions) do held[name]=key(pc,name) end
            refresh()
            return
        end
        if not draft then return end
        if not menu.showing() then screen="widget lost";close();return end
        local action,n=menu.take()
        for name,verb in pairs(actions) do
            if pressed(pc,name) and not action then action=verb end
        end
        if action then handle(action,n) end
    end
    local function canClick(pc,stage)
        return draft and stage=="paused" and alive(pc) and pc.bShowMouseCursor
            and not pc.bCinematicMode and pc:IsLocalController() and _SP.GetWorld()==uiWorld
            and pc.Pawn==uiPawn and alive(uiPawn) and not _SP.CameraSystem:IsObserveCameraActive()
            and _SP.WorldStateSystem:GetCurrentWorldState()==UE.EWorldState.EWS_Normal
    end
    local function update(dt,stage,profile,pc,pawn,cam)
        clock=clock+math.max(0,math.min(1,dt))
        if draft and (pc~=uiPC or not alive(pc) or uiPawn~=pc.Pawn or uiWorld~=_SP.GetWorld()) then close() end
        local playable=stage=="solid requested" and pc and pawn and cam
        if not playable then
            if owner or #journal>0 then pause("paused") end
            if not canClick(pc,stage) then
                if draft then close() end
                initialized,held=false,{}
                return
            end
        end
        if not loaded then load() end
        if not initialized then held={};initialized=true end
        if not pcall(controls,pc) then
            screen="UI unavailable at "..menu.step()
            pcall(close)
        end
        if playable and not fault then angles(pc,pawn,cam,profile) end
    end
    local function finish()
        pcall(close)
        for _=1,3 do if release() then break end end
        if #journal>0 then route="restore failed, restart game" end
        pcall(status,true)
    end
    return function(...)
        if fault then return end
        if not pcall(update,...) or fault then
            fault=true;route="angle module paused after error"
            finish()
        else pcall(status,false) end
    end,finish
end
