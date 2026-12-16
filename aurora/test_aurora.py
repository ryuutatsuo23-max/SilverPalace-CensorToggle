"""Exercise the Lua entry and exact licensed dependency in isolated Lua 5.4 states."""
from hashlib import sha256

from lupa.lua54 import LuaRuntime

BASE_SHA = "5a456a2396f5262ca320a1c83a9514d653e9693474a2ea5283d56ad2ef577691"
BASE = "DragoHorse_CensorNav_v2"

FIXTURE = r"""
local function valid(self) return not self.gone end
local function pos(x) return {X=x, Y=0, Z=0} end
local function array(items)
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
    function a:IsPlayerControlled() return self.player==true end
    function a:IsA(k) return k==self.kind end
    function a:K2_GetActorLocation() positions=positions+1;return pos(self.location) end
    local m={bVisible=true, bHiddenInGame=false, bOwnerNoSee=false, IsValid=valid,
             GetOwner=function(self) return self.other or a end, DitherByCameraOption=0, writes=0}
    function m:SetDitherByCameraOption(v) self.DitherByCameraOption=v; self.writes=self.writes+1 end
    a.mesh=m
    function a:K2_GetComponentsByClass(k)
        assert(k=="USkinnedMeshComponent")
        return array({self.mesh})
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
        pc.Pawn=makePawn(67);run(1);assert(cam.solid and cfg.CameraHideCheckRadius==1 and cfg.CollisionFadeRatio==0.25)
        pc.Pawn=makePawn(99);run(1);assert(cfg.CollisionFadeRatio==0.25)
        pc.Pawn=makePawn(87);run(1);solid();press();clear()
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
