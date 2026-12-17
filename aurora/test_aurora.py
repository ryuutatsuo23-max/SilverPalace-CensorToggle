"""Exercise the Lua entry and exact licensed dependency in isolated Lua 5.4 states."""
from hashlib import sha256

from lupa.lua54 import LuaRuntime

BASE_SHA = "5a456a2396f5262ca320a1c83a9514d653e9693474a2ea5283d56ad2ef577691"
BASE = "DragoHorse_CensorNav_v2"

FIXTURE = r"""
local function valid(self) return not self.gone end
function pos(x) return {X=x, Y=0, Z=0} end
function array(items)
    return {Length=function() return #items end, Get=function(_,i)
        assert(i>=1 and i<=#items); return items[i] end}
end
function makeCamera()
    return {IsValid=valid, EntryPointConfigMap={}, IsObserveCameraActive=function() return observe end,
        SetIgnoreDither=function(self, enable, reason)
            assert(reason==9 and type(enable)=="boolean")
            requests=requests+1; self.solid=enable
            if self.interrupt then self.interrupt=false; error("camera interrupted") end
        end}
end
function makeConfig()
    return {IsValid=valid, IsA=function(_,cls) return cls=="UNPCFlowConfig" end,
        CameraHideCheckRadius=140, CollisionFadeRatio=0.25}
end
function makeActor(x, cls)
    local a={bHidden=false, location=x, kind=cls or "AHumanFlowActor", IsValid=valid}
    function a:GetWorld() return self.otherWorld or world end
    function a:GetClass() return {GetName=function()return self.label end} end
    function a:GetAttachParentActor() return self.parent end
    function a:GetController() return self.controller end
    function a:IsPlayerControlled() return self.player==true end
    function a:IsA(k) return k==self.kind end
    function a:K2_GetActorLocation()
        positions=positions+1
        return {X=self.location, Y=self.y or 0, Z=self.z or 0}
    end
    local m={bVisible=true, bHiddenInGame=false, bOwnerNoSee=false, IsValid=valid,
             GetOwner=function(self) return self.other or a end, DitherByCameraOption=0, writes=0}
    function m:SetDitherByCameraOption(v) self.DitherByCameraOption=v; self.writes=self.writes+1 end
    a.mesh=m
    function a:K2_GetComponentsByClass(k)
        if k=="UStaticMeshComponent" then return array(self.static or {}) end
        assert(k=="USkinnedMeshComponent")
        return array(self.staticOnly and {} or {self.mesh})
    end
    return a
end
function makePawn(count)
    local a=makeActor(12,"Local")
    function a:K2_GetComponentsByClass(k)
        assert(k=="USPCameraProxyComponent")
        return array({{CameraEntryPointData={EPConfigs={Num=function()return count end}},EntryPointConfigMap={}}})
    end
    return a
end
requests,positions,lookups,now,peak,lastQuery=0,0,0,0,0,-10
world,pc,keys,files,state={}, {IsValid=valid,Pawn=makePawn(85)}, {}, {}, 1
function pc:IsLocalController() return not remote end
function pc:IsInputKeyDown(k) assert(k.KeyName=="F6");return keys.F6==true end
pc.PlayerCameraManager={GetCameraLocation=function()return pos(-300)end}
walker,other,scenery=makeActor(16),makeActor(500),makeActor(5,"Tree")
actors = {walker,other,scenery}
UE={EWorldState={EWS_Normal=1,EWS_Fight=2}, EKeys={F6={KeyName="F6"}}, FKey=function()return {}end,
    ECameraIgnoreDitherReason={CameraDebugger=9}, EDitherByCameraOption={FollowMesh=0, ForceOn=1, ForceOff=2},
    UGameplayStatics={
        GetPlayerController=function(w,i) assert(w==world and i==0);return pc end,
        GetAllActorsOfClass=function(w,cls)
            assert(w==world)
            lookups=lookups+1
            if checkInterval then assert(now-lastQuery>=0.499) end
            lastQuery=now
            if lookupError then error("lookup unavailable") end
            return array(actors)
        end}}
for _,cls in ipairs({"USPCameraProxyComponent","AHumanFlowActor","APatrolNPC","ASceneNPCActor",
                     "USkinnedMeshComponent","UNPCFlowConfig"}) do
    UE[cls]={StaticClass=function() return cls end}
end
cfg,cam=makeConfig(),makeCamera()
_SP={GetWorld=function()return world end, CameraSystem=cam, NPCFlowManager={IsValid=valid,NPCFlowConfig=cfg},
     WorldStateSystem={GetCurrentWorldState=function()return state end},
     PathUtil={DirectoryType={Saved=1}},LoadManager={},MakeClass=function()return {}end,
     BaseTypeUtil={},SPUtil={},CommonDefine={LuaFilePath={}}}
pref,log="DragoHorse_CensorToggle.txt","DragoHorse_CensorStatus.txt"
writes,reports=0,0
function _SP.LoadManager:LoadFileToString(path,tag,dir)
    assert(path==pref and tag=="DragoHorse_CensorToggle" and dir==1)
    return files[path]
end
function _SP.LoadManager:SaveStringToFile(path,text,dir)
    assert((path==pref or path==log) and dir==1)
    if path==pref then
        if noSave then return false end
        writes=writes+1
    else reports=reports+1 end
    files[path]=text
    return true
end
obj={CurPlayerPos=pos(12)}
function run(n)
    for i=1,n do
        positions=0;now=now+1/60
        mod.OnCoreTick(obj,1/60)
        peak=math.max(peak,positions)
    end
end
function press() keys.F6=true;run(1);keys.F6=false;run(1) end
function solid()
    assert(cam.solid and cfg.CameraHideCheckRadius==1 and cfg.CollisionFadeRatio==1,files[log])
end
function clear()
    assert(not cam.solid and cfg.CameraHideCheckRadius==140 and cfg.CollisionFadeRatio==0.25,files[log])
end
"""

CASES = {
    "solid and normal, F6 edge only, no scenery": """
        keys.F7=true;keys.F8=true;run(30);solid()
        assert(walker.mesh.DitherByCameraOption==2 and scenery.mesh.writes==0 and other.mesh.writes==0)
        keys.F6=true;run(120);clear()
        assert(writes==1 and files[pref]=="1" and walker.mesh.DitherByCameraOption==0)
        keys.F6=false;run(1);press();solid();assert(writes==2 and files[pref]=="0")
    """,
    "starting held and menu, observe, combat, cinematic, remote": """
        keys.F6=true;run(30);solid();assert(writes==0)
        pc.bShowMouseCursor=true;run(1);clear()
        pc.bShowMouseCursor=false;run(1);solid();assert(writes==0)
        state=2;run(1);clear();state=1;run(1);solid()
        observe=true;run(1);clear();observe=false;run(1);solid()
        pc.bCinematicMode=true;run(1);clear();pc.bCinematicMode=false;run(1);solid()
        remote=true;run(1);clear();assert(writes==0)
    """,
    "mount and foot, unknown profile, alternate key": """
        UE.EKeys=nil;run(10);solid()
        pc.Pawn=makePawn(67);run(1);solid()
        pc.Pawn=makePawn(99);run(1);assert(cam.solid and cfg.CollisionFadeRatio==0.25)
        pc.Pawn=makePawn(87);run(1);solid();press();clear()
    """,
    "no maps, same class for character and mount, dismount, both crossings retained": """
        local foot, mount = makePawn(99),makePawn(99)
        foot.label="SPCharacter";mount.label="SPCharacter"
        foot.K2_GetComponentsByClass=function()error("not exposed")end
        pc.Pawn=foot;run(10);solid()
        assert(files[log]:find("view=foot") and files[log]:find("profile source=pawn class"))
        press();clear()
        foot.parent=mount;pc.Pawn=mount;walker.z=210;press();solid()
        assert(files[log]:find("view=mount") and files[log]:find("attached rider"))
        assert(files[log]:find("mount crossing=contact + mesh",1,true))
        assert(walker.mesh.DitherByCameraOption==2)
        press();clear();assert(walker.mesh.DitherByCameraOption==0)
        pc.Pawn=foot;foot.parent=nil;walker.z=0;press();solid()
        assert(files[log]:find("view=foot") and files[log]:find("mount seen=yes"))
        assert(files[log]:find("foot crossing=contact + mesh",1,true))
    """,
    "start mounted without prior foot, accept attached rider only from local controller": """
        local mount,rider=makePawn(99),makePawn(87)
        pc.Pawn=mount; rider.label="SPCharacter"; rider.parent=mount;rider.controller=pc
        function mount:GetAttachedActors() return array({rider}) end
        run(3);solid();assert(files[log]:find("view=mount"))
        rider.controller={};run(135);assert(cfg.CollisionFadeRatio==0.25 and files[log]:find("view=unknown"))
        mount.label="SPMountCharacter";run(135);solid();assert(files[log]:find("view=mount"))
    """,
    "unavailable map methods and multiple proxies": """
        local map=setmetatable({},{__index=function(_,k)
            if k=="Length" then return function()return 67 end end
            error("field unavailable")
        end})
        function pc.Pawn:K2_GetComponentsByClass()
            return array({{}, {CameraEntryPointData={EPConfigs=map},EntryPointConfigMap={}}})
        end
        run(2);solid();assert(files[log]:find("view=mount") and files[log]:find("total 67"))
    """,
    "pedestrian reaches player between lookups and moves out again": """
        walker.location=300;run(2);assert(walker.mesh.writes==0)
        walker.location=12;run(7);assert(lookups==1 and walker.mesh.DitherByCameraOption==2)
        walker.location=300;run(7);assert(walker.mesh.DitherByCameraOption==0)
        pc.Pawn.location=300;run(7);assert(lookups==1 and walker.mesh.DitherByCameraOption==2)
        press();clear();assert(walker.mesh.DitherByCameraOption==0)
    """,
    "finite camera segment and hidden, foreign and instanced components": """
        pc.PlayerCameraManager.GetCameraLocation=function()return pos(-800)end
        walker.location=-400;walker.z=120;other.location=-400;other.y=110
        UE.UStaticMeshComponent={StaticClass=function()return "UStaticMeshComponent" end}
        UE.UInstancedStaticMeshComponent={StaticClass=function()return "UInstancedStaticMeshComponent" end}
        walker.staticOnly=true;walker.static={}
        for i=1,5 do
            local m=makeActor(1).mesh;m.other=walker
            function m:IsA(cls) return self.instanced and cls=="UInstancedStaticMeshComponent" end
            walker.static[i]=m
        end
        local s=walker.static
        s[1].instanced=true;s[2].other=other;s[3].bHiddenInGame=true;s[4].bOwnerNoSee=true
        s[5].bVisible=nil;s[5].IsVisible=function()return true end
        run(15);solid();assert(s[5].DitherByCameraOption==2 and other.mesh.writes==0)
        for i=1,4 do assert(s[i].writes==0) end
        walker.location=-1200;run(10);assert(s[5].DitherByCameraOption==0)
    """,
    "walker manager with weak config, no singleton, normal camera on release": """
        _SP.NPCFlowManager=nil
        walker.NPCFlowManager={IsValid=valid,GetWorld=function()return world end,
            NPCFlowConfig={Get=function() return cfg end}}
        run(130);solid();assert(files[log]:find("flow config=walker manager"))
        press();clear();assert(walker.mesh.DitherByCameraOption==0)
    """,
    "one contact reset recovery, no repeated writes or competing with ForceOn": """
        walker.location=-165;run(8);solid();assert(walker.mesh.writes==1)
        walker.location=12;walker.mesh.DitherByCameraOption=0;run(8)
        assert(walker.mesh.writes==2 and walker.mesh.DitherByCameraOption==2)
        walker.mesh.DitherByCameraOption=0;run(150)
        assert(walker.mesh.writes==2 and files[log]:find("walker reset retried=yes"))
        press();clear();assert(walker.mesh.writes==2)
        press();solid();walker.mesh.DitherByCameraOption=1;run(30)
        press();clear();assert(walker.mesh.writes==3 and walker.mesh.DitherByCameraOption==1)
    """,
    "typed world subsystem and keyed Lua maps": """
        local manager=_SP.NPCFlowManager
        _SP.NPCFlowManager=nil
        UE.UNPCFlowManager={StaticClass=function()return "managerClass" end}
        UE.UWorldSubsystem={StaticClass=function()return "worldBase" end}
        UE.UKismetMathLibrary={ClassIsChildOf=function(c,b)return c=="managerClass" and b=="worldBase" end}
        UE.USubsystemBlueprintLibrary={GetWorldSubsystem=function(w,c)
            assert(w==world and c=="managerClass");return manager end}
        local data={}
        for i=1,67 do data["key"..i]=i end
        pc.Pawn.CameraProxyComponent={CameraEntryPointData={EPConfigs=data},EntryPointConfigMap={}}
        run(20);solid();assert(files[log]:find("world subsystem") and files[log]:find("view=mount"))
        press();clear()
    """,
    "busy mounted street, prefetch and active budgets across all three classes": """
        actors={}
        local names={"AHumanFlowActor","APatrolNPC","ASceneNPCActor"}
        for i=1,510 do actors[i]=makeActor(55+i%90,names[i%3+1]) end
        walker.z=190;actors[511]=walker
        pc.Pawn=makePawn(67);checkInterval=true;run(600);solid()
        local touched=0
        for _,actor in ipairs(actors) do
            if actor.mesh.DitherByCameraOption==2 then touched=touched+1 end
        end
        assert(peak<=50 and lookups<=20 and touched==8 and walker.mesh.writes==1)
        assert(files[log]:find("mount crossing=contact + mesh",1,true))
        press();clear()
        for _,actor in ipairs(actors) do assert(actor.mesh.DitherByCameraOption==0) end
    """,
    "wrong world, wrong config type and defaults are never changed": """
        _SP.NPCFlowManager.GetWorld=function()return {}end
        run(3);assert(cfg.CameraHideCheckRadius==140)
        _SP.NPCFlowManager.GetWorld=nil;cfg.IsA=function()return false end
        run(70);assert(cfg.CameraHideCheckRadius==140)
        cfg=makeConfig();cfg.GetName=function()return "Default__NPCFlowConfig" end
        _SP.NPCFlowManager.NPCFlowConfig=cfg;run(70)
        assert(cam.solid and walker.mesh.DitherByCameraOption==2)
        assert(cfg.CameraHideCheckRadius==140 and cfg.CollisionFadeRatio==0.25)
    """,
    "world and controller handoff": """
        run(10);solid()
        local a,b=cam,cfg;cam,cfg=makeCamera(),makeConfig()
        _SP.CameraSystem=cam;_SP.NPCFlowManager.NPCFlowConfig=cfg;world={}
        run(1);solid()
        assert(not a.solid and b.CameraHideCheckRadius==140 and b.CollisionFadeRatio==0.25)
        pc.gone=true;run(1);clear()
    """,
    "missing NPC facilities leave core camera alone": """
        _SP.NPCFlowManager=nil;UE.EDitherByCameraOption=nil;run(180)
        assert(cam.solid and cfg.CameraHideCheckRadius==140 and walker.mesh.writes==0)
        press();clear()
    """,
    "foreign edits and new mesh owner": """
        run(10);solid();cfg.CollisionFadeRatio=0.7;walker.mesh.other=other
        press();assert(not cam.solid and cfg.CollisionFadeRatio==0.7 and walker.mesh.writes==1)
        assert(cfg.CameraHideCheckRadius==140)
    """,
    "walking away, changes elsewhere, limited actor types": """
        other.location=15;other.player=true;run(15);solid();assert(other.mesh.writes==0)
        walker.location=600;run(18);assert(walker.mesh.DitherByCameraOption==0)
        walker.location=12;run(110);assert(walker.mesh.DitherByCameraOption==2)
        walker.mesh.DitherByCameraOption=1;run(160);press();assert(walker.mesh.DitherByCameraOption==1)
        assert(other.mesh.writes==0 and scenery.mesh.writes==0)
    """,
    "oversized population and lookup errors": """
        for i=1,513 do actors[i]=walker end
        run(60);solid();assert(walker.mesh.writes==0)
        lookupError=true;run(90);solid();press();clear()
    """,
    "busy street, steady refresh, no per-frame reporting": """
        actors={};for i=1,512 do actors[i]=makeActor(i) end
        checkInterval=true;run(600);solid()
        assert(peak<=50 and lookups<=20 and reports<=4 and requests<=40)
        local count=0
        for _,actor in ipairs(actors) do
            if actor.mesh.DitherByCameraOption==2 then count=count+1 end
            assert(actor.mesh.writes<=1)
        end
        assert(count==8);press();clear()
        for _,actor in ipairs(actors) do assert(actor.mesh.DitherByCameraOption==0) end
    """,
    "no persistence and interrupted camera": """
        noSave=true; run(2);press();clear();assert(not files[pref] and files[log]:find("session only"))
        cam.interrupt=true;press();clear();assert(files[log]:find("paused after error"))
        local n=requests;run(180);assert(requests==n)
    """,
    "explicit shutdown preserves the original lifecycle": """
        run(45);solid();assert(mod.OnUnInitialize(obj,17)==29 and ended==17)
        clear();assert(walker.mesh.DitherByCameraOption==0)
    """,
}


def new_state(script, base):
    if sha256(base).hexdigest() != BASE_SHA:
        raise ValueError("Unexpected navigation dependency")
    lua = LuaRuntime(encoding=None, register_eval=False, register_builtins=False, max_memory=8*1024*1024)
    lua.execute(FIXTURE.encode())
    # Only the published module initializer runs with minimal engine stand-ins.
    # Replace teardown with a spy so no real navigation operation runs here.
    lua.eval(b"""function(source, dep, name)
        local env={_SP=_SP,UE=UE}
        local nav=assert(load(dep,"@navigation","b",env))()
        assert(type(nav.OnUnInitialize)=="function" and type(nav.OnCoreTick)=="function")
        nav.OnUnInitialize=function(self,n) assert(self==obj);ended=n;return 29 end
        local before={}
        for k,v in pairs(nav) do before[k]=v end
        env.require=function(k) assert(k==name);return nav end
        for _,k in ipairs({"math","assert","pairs","ipairs","type","setmetatable","pcall","table","next"}) do
            env[k]=_G[k]
        end
        mod=assert(load(source,"@toggle","t",env))()
        assert(mod==nav and mod.OnCoreTick~=before.OnCoreTick)
        for k,v in pairs(before) do
            if k~="OnCoreTick" and k~="OnUnInitialize" then assert(mod[k]==v) end
        end
    end""")(script, base, BASE.encode())
    return lua


def run(script, base):
    for title, case in CASES.items():
        new_state(script, base).execute(case.encode(), name=title.encode())
    initial = new_state(script, base)
    initial.execute(b"run(5);press();clear()")
    other = new_state(script, base)
    other.globals().files[b"DragoHorse_CensorToggle.txt"] = initial.eval(b"files[pref]")
    other.execute(b"run(45);clear();assert(requests==0 and writes==0);press();solid()")
    print(len(CASES)+1, "Lua 5.4 scenarios passed with the pinned navigation dependency")
