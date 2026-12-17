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
keyReads, preferenceReads = 0,0
function pc:IsInputKeyDown(k) keyReads=keyReads+1;return keys[k.KeyName]==true end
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
            local result={}
            for _,actor in ipairs(actors) do
                if actor:IsA(cls) then result[#result+1]=actor end
            end
            return array(result)
        end}}
for _,cls in ipairs({"USPCameraProxyComponent","AHumanFlowActor","ANPCCharacter","APatrolNPC","ASceneNPCActor",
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
    preferenceReads=preferenceReads+1
    assert(path==pref and tag=="DragoHorse_CensorToggle" and dir==1)
    return files[path]
end
function _SP.LoadManager:SaveStringToFile(path,text,dir)
    assert((path==pref or path==log) and dir==1)
    if path==pref then
        if noSave then return false end
        writes=writes+1
    else reports=reports+1;if noSave then return false end end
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
function pauseGame() observe=true;run(1) end
function resumeGame() observe=false;run(1) end
function setupRegistry()
    _SP.NPCFlowManager=nil
    _SP.OwningGameInstance={IsValid=valid}
    world.OwningGameInstance=_SP.OwningGameInstance
    UE.UNPCFlowManager={StaticClass=function()return "UNPCFlowManager" end}
    flow={IsValid=valid,IsA=function(_,kind)return kind=="UNPCFlowManager" end,
          GetWorld=function()return world end,NPCFlowConfig=cfg}
    registryCalls=0
    local systems={IsValid=valid}
    function systems:GetGameSystem(kind)
        assert(self==systems and kind=="UNPCFlowManager")
        registryCalls=registryCalls+1
        return flow
    end
    UE.USPGameSystemManager={Get=function(instance)assert(instance==_SP.OwningGameInstance);return systems end}
end
function solid()
    assert(cam.solid and cfg.CameraHideCheckRadius==1 and cfg.CollisionFadeRatio==1,files[log])
end
function clear()
    assert(not cam.solid and cfg.CameraHideCheckRadius==140 and cfg.CollisionFadeRatio==0.25,files[log])
end
"""

CASES = {
    "last live failure, empty flow actors, actual game system lookup, mounted and on foot": """
        setupRegistry()
        walker.kind="ANPCCharacter";walker.location=220
        actors={walker}
        local rider=makePawn(99);rider.label="SPCharacter";pc.Pawn=rider
        run(48);solid();assert(walker.mesh.writes==0)
        walker.location=190;run(7);walker.location=130;run(75)
        assert(files[log]:find("HumanFlowActor=empty") and files[log]:find("NPCCharacter=found"))
        assert(files[log]:find("foot moving NPC=ANPCCharacter (motion)",1,true))
        assert(files[log]:find("foot crossing=contact + mesh",1,true))
        assert(files[log]:find("foot flow=game system, radius adjusted, contact adjusted",1,true))
        local mount=makePawn(99);mount.label="SPCharacter";rider.parent=mount;pc.Pawn=mount
        function mount:GetActorForwardVector()return pos(1)end
        walker.location=280;walker.z=210;run(50)
        walker.location=240;run(10);assert(walker.mesh.DitherByCameraOption==2)
        walker.location=205;run(75);solid()
        assert(files[log]:find("view=mount") and files[log]:find("mount crossing=contact + mesh",1,true))
        assert(files[log]:find("mount flow=game system, radius adjusted, contact adjusted, horse radius absent",1,true))
        assert(registryCalls<=7)
        rider.parent=nil;pc.Pawn=rider;run(1);solid();assert(walker.mesh.DitherByCameraOption==0)
        pauseGame();clear()
    """,
    "sole game system with no pedestrian actors, no input API, no stale preference": """
        setupRegistry(); actors={};files[pref]="1";pc.IsInputKeyDown=nil
        run(140);solid();assert(registryCalls==3 and files[log]:find("game system=NPCFlowManager found"))
        assert(files[log]:find("foot crossing=none") and files[pref]=="1")
        pc.Pawn=makePawn(67);run(140);solid()
        assert(files[log]:find("mount flow=game system") and files[log]:find("NPC parts=unchanged"))
        pauseGame();clear()
    """,
    "valid weak object wrapper and mounted restore through navigation shutdown": """
        setupRegistry();pc.Pawn=makePawn(67)
        flow.NPCFlowConfig={IsValid=valid,Get=function()return cfg end}
        run(3);solid();assert(files[log]:find("mount flow=game system"))
        assert(mod.OnUnInitialize(obj,17)==29 and ended==17)
        clear();assert(walker.mesh.DitherByCameraOption==0)
    """,
    "horse radius only on live flow config and only until dismount": """
        setupRegistry(); cfg.HorseCollisionFadeRadius=195
        local scene={HorseCollisionFadeRadius=330,CollisionFadeRadius=120}
        cfg.DPlayerCollisionData=scene;cfg.CollisionFadeRadius=125
        run(5);solid();assert(cfg.HorseCollisionFadeRadius==195)
        pc.Pawn=makePawn(67);run(5);solid();assert(cfg.HorseCollisionFadeRadius==1)
        pc.Pawn=makePawn(85);run(5);solid();assert(cfg.HorseCollisionFadeRadius==195)
        pc.Pawn=makePawn(67);run(5);cfg.HorseCollisionFadeRadius=178
        pauseGame();clear();assert(cfg.HorseCollisionFadeRadius==178)
        assert(scene.HorseCollisionFadeRadius==330 and scene.CollisionFadeRadius==120 and cfg.CollisionFadeRadius==125)
    """,
    "moving subtype, rain subtype and player exclusion even on first sample": """
        setupRegistry()
        UE.ENPCSubType={eNPC_SubType_Pedestrian_Moving=21,eNPC_SubType_Pedestrian_Moving_Rainy=22}
        actors={}
        for i=1,3 do
            actors[i]=makeActor(12,"ANPCCharacter");actors[i].NPCSubType=i==2 and 22 or 21
        end
        actors[3].player=true
        run(130);solid();assert(actors[1].mesh.writes==1 and actors[2].mesh.writes==1)
        assert(actors[3].mesh.writes==0 and files[log]:find("ANPCCharacter (moving subtype)",1,true))
        pauseGame();clear();assert(actors[1].mesh.writes==2 and actors[2].mesh.writes==2)
    """,
    "moving scene and patrol NPCs, player motion is not NPC movement": """
        setupRegistry()
        actors={makeActor(20,"ASceneNPCActor"),makeActor(15,"APatrolNPC"),makeActor(17,"ANPCCharacter")}
        run(125);solid();pc.Pawn.location=64;run(125)
        assert(files[log]:find("foot crossing=none") and actors[3].mesh.writes==0)
        actors[1].location=32;run(125)
        assert(files[log]:find("ASceneNPCActor (motion)",1,true))
        actors[2].location=30;run(125)
        assert(files[log]:find("APatrolNPC (motion)",1,true))
        pauseGame();clear()
    """,
    "only near a mount's front and rear, not lateral bystanders": """
        setupRegistry();pc.Pawn=makePawn(67)
        function pc.Pawn:GetActorForwardVector()return pos(1)end
        actors={makeActor(242),makeActor(12),makeActor(242)};actors[2].y=230;actors[3].y=200
        run(12);solid()
        assert(actors[1].mesh.writes==1 and actors[2].mesh.writes==0 and actors[3].mesh.writes==0)
        pc.PlayerCameraManager.GetCameraLocation=function()return pos(312)end
        actors[1].location=-218;actors[3].location=-220;run(12)
        assert(actors[1].mesh.writes==1 and actors[2].mesh.writes==0 and actors[3].mesh.writes==0)
        pauseGame();clear()
    """,
    "wrong system context or class, delayed config, replace and restore": """
        setupRegistry();world.OwningGameInstance={};run(5)
        assert(registryCalls==0 and cfg.CollisionFadeRatio==0.25)
        world.OwningGameInstance=_SP.OwningGameInstance
        local validType=flow.IsA;flow.IsA=function()return false end
        run(70);assert(cfg.CollisionFadeRatio==0.25)
        flow.IsA=validType;flow.GetWorld=function()return {}end
        run(70);assert(cfg.CollisionFadeRatio==0.25)
        flow.GetWorld=nil;flow.NPCFlowConfig=nil;run(70);assert(cfg.CollisionFadeRatio==0.25)
        flow.NPCFlowConfig=cfg;run(70);solid()
        local prior=cfg;cfg=makeConfig();flow.NPCFlowConfig=cfg;run(70);solid()
        assert(prior.CollisionFadeRatio==0.25 and prior.CameraHideCheckRadius==140)
        flow.gone=true;run(70);assert(cam.solid and cfg.CollisionFadeRatio==0.25)
    """,
    "registry fault cannot disable working visibility": """
        setupRegistry()
        UE.USPGameSystemManager.Get=function()error("not exposed")end
        run(140);assert(cam.solid and cfg.CollisionFadeRatio==0.25)
        assert(walker.mesh.DitherByCameraOption==2 and files[log]:find("registry lookup failed"))
        pauseGame();clear()
    """,
    "Aurora only, no hotkeys or saved preference, no scenery": """
        files[pref]="1"; keys.F7=true;keys.F8=true;run(30);solid()
        assert(walker.mesh.DitherByCameraOption==2 and scenery.mesh.writes==0 and other.mesh.writes==0)
        keys.F6=true;run(120);solid()
        pauseGame();clear();assert(walker.mesh.DitherByCameraOption==0)
        keys.F6=false;resumeGame();solid()
        assert(keyReads==0 and writes==0 and preferenceReads==0 and files[pref]=="1")
        assert(files[log]:find("control=Aurora only") and not files[log]:find("F6"))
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
    "mount and foot, unknown profile, key API absent": """
        UE.EKeys=nil;run(10);solid()
        pc.Pawn=makePawn(67);run(1);solid()
        pc.Pawn=makePawn(99);run(1);assert(cam.solid and cfg.CollisionFadeRatio==0.25)
        pc.Pawn=makePawn(87);run(1);solid();pauseGame();clear()
    """,
    "no maps, same class for character and mount, dismount, both crossings retained": """
        local foot, mount = makePawn(99),makePawn(99)
        foot.label="SPCharacter";mount.label="SPCharacter"
        foot.K2_GetComponentsByClass=function()error("not exposed")end
        pc.Pawn=foot;run(10);solid()
        assert(files[log]:find("view=foot") and files[log]:find("profile source=pawn class"))
        pauseGame();clear()
        foot.parent=mount;pc.Pawn=mount;walker.z=210;resumeGame();run(125);solid()
        assert(files[log]:find("view=mount") and files[log]:find("attached rider"))
        assert(files[log]:find("mount crossing=contact + mesh",1,true))
        assert(walker.mesh.DitherByCameraOption==2)
        pauseGame();clear();assert(walker.mesh.DitherByCameraOption==0)
        pc.Pawn=foot;foot.parent=nil;walker.z=0;resumeGame();run(125);solid()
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
        pauseGame();clear();assert(walker.mesh.DitherByCameraOption==0)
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
        pauseGame();clear();assert(walker.mesh.DitherByCameraOption==0)
    """,
    "one contact reset recovery, no repeated writes or competing with ForceOn": """
        walker.location=-165;run(8);solid();assert(walker.mesh.writes==1)
        walker.location=12;walker.mesh.DitherByCameraOption=0;run(8)
        assert(walker.mesh.writes==2 and walker.mesh.DitherByCameraOption==2)
        walker.mesh.DitherByCameraOption=0;run(150)
        assert(walker.mesh.writes==2 and files[log]:find("walker reset retried=yes"))
        pauseGame();clear();assert(walker.mesh.writes==2)
        resumeGame();solid();walker.mesh.DitherByCameraOption=1;run(30)
        pauseGame();clear();assert(walker.mesh.writes==3 and walker.mesh.DitherByCameraOption==1)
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
        pauseGame();clear()
    """,
    "busy mounted street, prefetch and active budgets across four classes": """
        actors={}
        local names={"AHumanFlowActor","APatrolNPC","ASceneNPCActor","ANPCCharacter"}
        for i=1,510 do actors[i]=makeActor(55+i%90,names[i%4+1]) end
        walker.z=190;actors[511]=walker
        pc.Pawn=makePawn(67);checkInterval=true;run(600);solid()
        local touched=0
        for _,actor in ipairs(actors) do
            if actor.mesh.DitherByCameraOption==2 then touched=touched+1 end
        end
        assert(peak<=50 and lookups<=20 and touched==8 and walker.mesh.writes==1)
        assert(files[log]:find("mount crossing=contact + mesh",1,true))
        pauseGame();clear()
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
        pauseGame();clear()
    """,
    "foreign edits and new mesh owner": """
        run(10);solid();cfg.CollisionFadeRatio=0.7;walker.mesh.other=other
        pauseGame();assert(not cam.solid and cfg.CollisionFadeRatio==0.7 and walker.mesh.writes==1)
        assert(cfg.CameraHideCheckRadius==140)
    """,
    "walking away, changes elsewhere, limited actor types": """
        other.location=15;other.player=true;run(15);solid();assert(other.mesh.writes==0)
        walker.location=600;run(18);assert(walker.mesh.DitherByCameraOption==0)
        walker.location=12;run(110);assert(walker.mesh.DitherByCameraOption==2)
        walker.mesh.DitherByCameraOption=1;run(160);pauseGame();assert(walker.mesh.DitherByCameraOption==1)
        assert(other.mesh.writes==0 and scenery.mesh.writes==0)
    """,
    "oversized population and lookup errors": """
        for i=1,513 do actors[i]=walker end
        run(60);solid();assert(walker.mesh.writes==0)
        lookupError=true;run(90);solid();pauseGame();clear()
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
        assert(count==8);pauseGame();clear()
        for _,actor in ipairs(actors) do assert(actor.mesh.DitherByCameraOption==0) end
    """,
    "missing status output and interrupted camera": """
        noSave=true; run(2);solid();assert(not files[log] and not files[pref])
        pauseGame();clear();noSave=false
        cam.interrupt=true;resumeGame();clear();assert(files[log]:find("paused after error"))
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
    for token in (b"IsInputKeyDown", b"UE.EKeys", b"UE.FKey", b"DragoHorse_CensorToggle.txt", b"LoadFileToString"):
        if token in script:
            raise ValueError(f"Aurora-only entry still references {token!r}")
    for title, case in CASES.items():
        state = new_state(script, base)
        state.execute(case.encode(), name=title.encode())
        state.execute(b"assert(keyReads==0 and preferenceReads==0 and writes==0)")
    print(len(CASES), "Lua 5.4 scenarios passed with the pinned navigation dependency")
