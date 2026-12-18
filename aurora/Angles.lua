-- This observer measures where gameplay stops the tilt. Read after the
-- original fade tick. Never write a controller, menu, pawn or camera property.
return function(api)
    local call,field=api.call,api.field
    local output="DragoHorse_AnglesStatus.txt"
    local clock,nextSample,nextWrite=0,0,0
    local mode,last,owner,target,manager="waiting"
    local failed=false
    local records={foot={},mount={},combat={},["observe foot"]={},["observe mount"]={}}
    local pitch,combat=api.pitch,api.combat

    local function number(n)
        if n then return ("%.1f"):format(n) end
        return "?"
    end
    local function span(row)
        return "view="..number(row.lo).." to "..number(row.hi)..
            " control="..number(row.a).." to "..number(row.b)..
            " held down="..number(row.down).." up="..number(row.up)
    end
    local function report(force)
        if not force and clock<nextWrite then return end
        nextWrite=clock+2
        local body=table.concat({"Censor Toggle Aurora 0.3.1",
            "control=Aurora only","state="..mode,"units=degrees, down negative, up positive",
            "held=minimum excursion sustained across four samples",
            "foot "..span(records.foot),"mount "..span(records.mount),
            "combat "..span(records.combat),
            "observe foot "..span(records["observe foot"]),
            "observe mount "..span(records["observe mount"]),
            "observe starts="..closeView.starts,
            "last observe="..closeView.last.." profile="..closeView.profile.." fov="..number(closeView.lens),
            "last observe block="..closeView.blocked,
            "fade gate="..combat.gate, "last fight check="..combat.last,
            "combat starts="..combat.starts, "last combat exit="..combat.cut,
            "last blocked tilt="..combat.blocked.." control="..number(combat.blockInput)..
            " view="..number(combat.blockPitch).." fov="..number(combat.blockLens),
            "matched pullbacks="..combat.pullbacks, "exploration returns="..combat.returns,
            "last return from="..combat.previous.." after="..number(combat.returnDelay).."s",
            "return requests="..combat.refreshes},"\n")
        if body~=last then
            local ok,done=pcall(api.write,output,body)
            if ok and done then last=body end
        end
    end

    local window={}
    local function reset(status)
        if owner then window={} end
        mode,owner,target,manager=status,nil,nil,nil
    end
    local function observe(dt,stage,profile,pc,pawn)
        clock=clock+math.max(0,math.min(1,dt))
        local inspecting = stage == observeStage
        if inspecting then profile = "observe " .. (profile or "unknown")
        elseif stage=="combat solid requested" then profile="combat"
        elseif stage~="solid requested" then return reset("paused") end
        if not pc or not pawn or not records[profile] then
            return reset("paused")
        end
        if owner~=pawn or mode~=profile or dt>.25 then
            reset("waiting")
            nextSample=clock+.35
            owner,mode=pawn,profile
        end
        if clock<nextSample then return end
        nextSample=clock+.10
        local view=call(pc,"GetViewTarget")
        local mgr=field(pc,"PlayerCameraManager")
        if not (call(pc,"IsLocalController")==true and call(view,"IsValid")==true
            and call(mgr,"IsValid")==true and field(pc,"Pawn")==pawn and
            (view==pawn or api.className(view)=="SPCameraManagerProxyActor")) then
            return reset("other view")
        end
        local fov=call(mgr,"GetFOVAngle")
        if type(fov)~="number" or not (fov >= (inspecting and 59 or 70) and fov <= (inspecting and 95 or 105)) or call(pawn,"IsAiming")==true then
            return reset("special view")
        end
        if target~=view or manager~=mgr then
            window={}
            target,manager=view,mgr
        end
        local p=pitch(call(mgr,"GetCameraRotation"))
        local c=pitch(call(pc,"GetControlRotation"))
        local r=records[profile]
        if c then r.a=math.min(r.a or c,c);r.b=math.max(r.b or c,c) end
        if not p then window={};return end
        r.lo=math.min(r.lo or p,p);r.hi=math.max(r.hi or p,p)
        if #window==4 then table.remove(window,1) end
        window[#window+1]=p
        if #window==4 then
            local up=math.min(table.unpack(window))
            local down=math.max(table.unpack(window))
            if up>0 then r.up=math.max(r.up or up,up) end
            if down<0 then r.down=math.min(r.down or down,down) end
        end
    end
    return function(...)
        if failed then return end
        if not pcall(observe,...) then
            failed=true
            mode="angle measurements paused after error"
        end
        pcall(report,failed)
    end,function() pcall(report,true) end
end
