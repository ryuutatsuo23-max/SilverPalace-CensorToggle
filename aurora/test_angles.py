"""Verify the exact combined fade and observation script in isolated Lua states."""
import test_aurora as stable

ENGINE = r"""
local persist=_SP.LoadManager.SaveStringToFile
saves=0
function _SP.LoadManager:SaveStringToFile(path,text,dir)
    if path=="DragoHorse_AnglesStatus.txt" then
        assert(dir==1)
        if badOutput then error("disk not available") end
        report=text
        saves=saves+1
        return true
    end
    return persist(self,path,text,dir)
end
local function alive(o) return not o.gone end
manager=pc.PlayerCameraManager
manager.IsValid=alive
function manager:GetFOVAngle() return fov or 90 end
function manager:GetCameraRotation() return {Pitch=tilt or 0} end
function pc:GetControlRotation() return {Pitch=control or tilt or 0} end
target=makeActor(0);target.label="SPCameraManagerProxyActor"
function pc:GetViewTarget() return target end
function pc.Pawn:IsAiming() return aiming end
aiming=false
function fight(p)
    state=UE.EWorldState.EWS_Fight
    fov=80;tilt=p;control=nil
    cam.CoreModule={OriginCameraBoneInfo={SpringArmLength=420,SocketOffset={Y=0,Z=40}}}
end
function protected()
    assert(cam.solid and cfg.CameraHideCheckRadius==140 and cfg.CollisionFadeRatio==0.25,files[log])
    assert(walker.mesh.DitherByCameraOption==0)
end
function shoulder(fraction)
    local bone=cam.CoreModule.OriginCameraBoneInfo
    bone.SocketOffset={Y=70*fraction,Z=40-75*fraction}
    bone.SpringArmLength=420-200*fraction
    fov=80+10*fraction
end
function has(s) assert(report and report:find(s,1,true),report) end
function stop()
    assert(mod.OnUnInitialize(obj,17)==29 and ended==17)
    assert(not cam.solid)
end
function ride()
    local rider=pc.Pawn
    pc.Pawn=makePawn(99);pc.Pawn.label="SPCharacter"
    rider.parent=pc.Pawn;rider.label="SPCharacter"
    function pc.Pawn:GetAttachedActors() return array({rider}) end
end
"""

CASES = {
    "standard angles recover after ordinary combat and steep downward combat": """
        fight(35);run(60);clear()
        state=1;shoulder(1);run(1);solid();cam.solid=false;run(1);solid()
        run(45);fight(-60);run(35);protected()
        state=1;shoulder(1);run(45);solid();stop()
        has("exploration returns=2");has("return requests=6")
    """,
    "Preview 1 observed limits and real mounted classification": """
        tilt=300;run(65);tilt=35;run(55);solid()
        ride();tilt=-60;run(62);tilt=35;run(55);solid()
        stop()
        local result="view=-60.0 to 35.0 control=-60.0 to 35.0 held down=-60.0 up=35.0"
        has("foot "..result);has("mount "..result)
    """,
    "full range on foot and mount with separate control and view": """
        tilt=-89.9;run(70);tilt=89.9;run(60)
        ride();control=35;tilt=89.9;run(60);tilt=270.1;control=300;run(62)
        solid();stop()
        has("foot view=-89.9 to 89.9 control=-89.9 to 89.9 held down=-89.9 up=89.9")
        has("mount view=-89.9 to 89.9 control=-60.0 to 35.0 held down=-89.9 up=89.9")
    """,
    "single-frame spike is not a sustained tilt": """
        tilt=35;run(60);tilt=89.9;run(7);tilt=35;run(55);stop()
        has("foot view=35.0 to 89.9");has("held down=? up=35.0")
    """,
    "ignore cutscenes, menus, special lenses, camera mode, aiming and remote views": """
        tilt=18;run(50);tilt=89.9;state=2;run(60);clear()
        state=1;observe=true;run(60);observe=false
        pc.bCinematicMode=true;run(60);pc.bCinematicMode=false
        pc.bShowMouseCursor=true;run(60);pc.bShowMouseCursor=false
        remote=true;run(60);remote=false
        fov=50;run(60);fov=90;aiming=true;run(60);aiming=false
        target=makeActor(1);run(60);target=pc.Pawn;tilt=16;run(60)
        solid();stop();has("foot view=16.0 to 18.0")
    """,
    "steady frame rate, no keyboard or saved preferences, bounded logging": """
        keys.F9=true;keys.F6=true;keys.F7=true;keys.F8=true
        files[pref]="0";tilt=12;run(1200)
        assert(saves<=3 and files[pref]=="0" and not files["DragoHorse_CensorAngles.txt"])
        solid();stop();has("up=12.0")
    """,
    "unavailable camera or output cannot disable fading or navigation": """
        badOutput=true;pc.PlayerCameraManager=nil;run(140);solid()
        pc.PlayerCameraManager=manager;badOutput=false;run(145)
        solid();stop();has("foot view=0.0 to 0.0")
    """,
    "invalid angle samples and no changes to the game camera": """
        manager.ViewPitchMax=89.9;manager.ViewPitchMin=-89.9
        tilt=0/0;run(50);tilt=130;run(45);tilt=5;run(125);solid()
        assert(manager.ViewPitchMax==89.9 and manager.ViewPitchMin==-89.9)
        stop();has("foot view=5.0 to 5.0")
    """,
    "shutdown after a switch cannot combine two short holds": """
        tilt=85;run(33);ride();run(32);stop()
        has("foot view=85.0 to 85.0 control=85.0 to 85.0 held down=? up=?")
        has("mount view=85.0 to 85.0 control=85.0 to 85.0 held down=? up=?")
    """,
    "combat at either extreme, no crowd work and clean return to exploration": """
        run(120);solid();local n=lookups
        fight(89.9);run(1);clear();run(125);protected()
        assert(files[log]:find("camera=combat solid requested",1,true))
        tilt=270.1;run(1);clear();run(130);protected()
        assert(lookups==n)
        tilt=0;run(1);clear();state=1;run(1);solid();stop()
        has("combat view=-89.9 to 89.9 control=-89.9 to 89.9 held down=-89.9 up=89.9")
        has("combat starts=2");has("fade gate=exploration")
    """,
    "Ultimate lens cut, transient return to 80 and delayed recovery": """
        fight(-87);run(70);protected()
        fov=54.4;run(1);clear()
        fov=80;run(3);clear();fov=54.5;run(1);clear()
        fov=80;control=-87;tilt=5;run(50);clear()
        tilt=-87;run(2);clear();run(55);protected()
        stop();has("last combat exit=special lens");has("combat starts=2")
        has("last blocked tilt=view diverged control=-87.0 view=5.0 fov=80.0")
    """,
    "cinematic, dialogue, cursor, observe, aim and local ownership": """
        fight(86);run(20);protected()
        pc.bCinematicMode=true;run(1);clear();pc.bCinematicMode=false;run(20);protected()
        state=9;run(1);clear();run(30);clear();state=2;run(20);protected()
        pc.bShowMouseCursor=true;run(1);clear();pc.bShowMouseCursor=false;run(20);protected()
        observe=true;run(1);clear();observe=false;run(20);protected()
        aiming=true;run(1);clear();aiming=false;run(20);protected()
        remote=true;run(1);clear();remote=false;run(20);protected()
        pc.IsLocalController=nil;run(1);clear();stop()
    """,
    "unknown or missing fight enum and unreadable pitch fail closed": """
        fight(84);UE.EWorldState.EWS_Fight=nil;run(35);clear()
        UE.EWorldState.EWS_Fight=22;run(35);clear()
        state=22;control=0/0;run(35);clear();control=180;run(35);clear()
        control=84;tilt=0/0;run(35);clear()
        tilt=84;run(25);protected()
        pc.GetControlRotation=function()error("no rotation")end;run(1);clear()
        state=1;run(2);solid();stop()
    """,
    "view ownership, skill camera, swap during Ultimate, transition straight out": """
        fight(72);run(15);protected()
        local proxy=target
        target=makeActor(4);target.label="SkillCamera";run(1);clear();run(20);clear()
        target=proxy;run(2);clear();run(15);protected()
        pc.Pawn=makePawn(85);run(1);clear();run(15);protected()
        target=pc.Pawn;run(1);clear();run(15);protected()
        pc.Pawn=makePawn(85);run(20);clear()
        target=pc.Pawn;run(15);protected()
        fov=54;pc.Pawn=makePawn(85);target=proxy;run(25);clear()
        state=1;fov=90;tilt=10;run(1);solid();stop()
    """,
    "held high angle with a compressed boom, aim preset, missing optional rig": """
        fight(89);manager.GetCameraLocation=function()return pos(15)end
        run(25);protected()
        local bone=cam.CoreModule.OriginCameraBoneInfo
        bone.SocketOffset={Y=75,Z=-10};run(1);clear();run(15);clear()
        bone.SocketOffset={Y=0,Z=0};run(15);clear()
        cam.CoreModule=nil;pc.Pawn.IsAiming=nil;run(15);protected()
        control=-89;run(1);clear();run(20);clear()
        control=89;run(20);protected();stop()
    """,
    "ordinary combat stays native, hysteresis prevents repeated toggles": """
        fight(12);run(160);clear();assert(requests==0 and lookups==0)
        tilt=35;run(15);clear();tilt=36;run(15);protected()
        for i=1,25 do tilt=33+i%5;run(1);protected() end
        tilt=27;run(1);clear();tilt=34;run(35);clear()
        stop();has("combat starts=1");has("last combat exit=ordinary tilt")
    """,
    "timing discontinuity, invalid target and failed camera request": """
        fight(-73);run(15);protected()
        mod.OnCoreTick(obj,0.3);clear();run(15);protected()
        target.gone=true;run(1);clear();target.gone=false;run(15);protected()
        pc.PlayerCameraManager=nil;run(1);clear();pc.PlayerCameraManager=manager
        cam.interrupt=true;run(25);clear();assert(files[log]:find("paused after error"))
        stop()
    """,
    "blocked combat view remains diagnosable after exploration and shutdown": """
        fight(89);fov=54.4;run(1);clear();state=1;tilt=20;fov=90;run(10);solid()
        stop();has("last blocked tilt=special lens control=89.0 view=? fov=54.4")
        has("combat starts=0")
    """,
    "mount before and after combat restores its own crowd settings": """
        cfg.HorseCollisionFadeRadius=195
        local rider=pc.Pawn;ride();local mount=pc.Pawn
        run(30);solid();assert(cfg.HorseCollisionFadeRadius==1)
        pc.Pawn=rider;rider.parent=nil;fight(89);run(20);protected()
        assert(cfg.HorseCollisionFadeRadius==195)
        state=1;pc.Pawn=mount;rider.parent=mount;run(1);solid()
        assert(cfg.HorseCollisionFadeRadius==1);stop();assert(cfg.HorseCollisionFadeRadius==195)
    """,
    "at 30 to 240 fps, bounded fade writes and no crowd queries or repeated reports": """
        fight(-74)
        for _,fps in ipairs({30,60,120,144,240}) do
            tilt=0;run(1);clear();tilt=-74
            local start=requests
            for i=1,fps*5 do mod.OnCoreTick(obj,1/fps) end
            protected();assert(requests-start<=20 and lookups==0)
        end
        stop();has("combat starts=5");assert(saves<=14 and reports<=14)
    """,
    "direct exit refreshes immediately even with time left on the combat timer": """
        fight(89);run(12);protected()
        local n=requests
        cam.solid=false;state=1;shoulder(1);run(1);solid();assert(requests==n+1)
        cam.solid=false;run(1);solid();assert(requests==n+2)
        run(30);solid();assert(requests==n+6)
        stop();has("exploration returns=1");has("return requests=6")
        has("last return from=protected")
    """,
    "simulated Ultimate exit through an unknown world and late camera reset": """
        fight(89);run(20);protected()
        fov=54.4;run(1);clear();local n=requests
        control=71.2;fov=70;run(110);clear()
        state=9;shoulder(1);tilt=71.2;run(210);clear();assert(requests==n)
        state=1;run(1);solid();cam.solid=false;run(1);solid()
        run(30);solid();stop()
        has("last return from=other world state");has("return requests=6")
        has("matched pullbacks=0")
    """,
    "continuous player tilt survives fight-to-shoulder blend with no off pulse": """
        fight(-88);run(14);protected()
        local writes=cam.SetIgnoreDither
        function cam:SetIgnoreDither(flag,reason)
            assert(flag,"unexpected release");return writes(self,flag,reason)
        end
        for i=1,24 do shoulder(i/24);run(1);protected() end
        assert(lookups==0)
        state=1;run(1);solid();cam.SetIgnoreDither=writes;stop()
        has("matched pullbacks=1");has("last return from=pullback");has("combat starts=1")
    """,
    "a special lens or an unconfirmed camera cannot rearm on a shoulder pose": """
        fight(80);shoulder(1);run(15);clear()
        shoulder(0);run(12);protected();fov=54.5;run(1);clear()
        shoulder(1);run(10);clear();state=1;run(1);solid();stop()
        has("matched pullbacks=0")
    """,
    "a held shoulder pose expires and cannot renew its own timer": """
        fight(86);run(18);protected()
        shoulder(0.7);run(20);protected();run(20);clear();run(120);clear()
        state=1;run(1);solid();stop();has("matched pullbacks=1")
    """,
    "skill widening, aim, owner change and missing geometry reject pullback": """
        fight(87);run(20);protected();fov=86;run(1);clear()
        fight(87);run(20);protected();shoulder(0.6)
        function pc:IsLookInputIgnored() return true end
        run(1);clear();pc.IsLookInputIgnored=nil
        fight(87);run(20);protected();shoulder(0.6);aiming=true;run(1);clear()
        aiming=false;fight(87);run(20);protected()
        shoulder(0.6);pc.Pawn=makePawn(85);run(1);clear()
        fight(87);run(20);protected();shoulder(0.6);cam.CoreModule=nil;run(1);clear()
        fight(87);run(20);protected();shoulder(0.6);tilt=55;control=87;run(1);clear()
        stop();has("matched pullbacks=0")
    """,
    "handoff waits for scripted actor, look lock and close-up even in normal state": """
        fight(74);run(20);protected()
        local proxy=target
        state=1;target=makeActor(1);target.label="DialogueCamera"
        run(1);clear();local n=requests;run(25);clear()
        target=proxy;function pc:IsLookInputIgnored() return true end
        run(25);clear();pc.IsLookInputIgnored=nil
        fov=54.4;run(15);clear();assert(requests==n)
        fov=60;run(1);solid();stop();has("last return from=return camera busy")
    """,
    "cinematic and other game camera gates override every recovery pulse": """
        fight(-79);run(15);state=1;run(1);solid()
        pc.bCinematicMode=true;run(1);clear();local n=requests;run(10);clear()
        pc.bCinematicMode=false;pc.bShowMouseCursor=true;run(5);clear()
        pc.bShowMouseCursor=false;observe=true;run(10);clear()
        observe=false;state=9;run(60);clear();assert(requests==n)
        state=1;run(1);solid();stop();has("return requests=1")
    """,
    "long scene and changed pawn do not inherit an extra burst": """
        fight(70);run(20);state=9;run(380);clear()
        state=1;run(1);solid();local n=requests;run(8);assert(requests==n)
        fight(72);run(20);state=1;pc.Pawn=makePawn(85);run(1);solid()
        n=requests;run(8);assert(requests==n)
        stop();has("exploration returns=0")
    """,
    "separate exits at 30 to 240 fps refresh at most six times and resume normal cadence": """
        for _,fps in ipairs({30,60,120,144,240}) do
            fight(83);run(16);protected()
            local n=requests;state=1;shoulder(1)
            for i=1,math.floor(fps*0.55) do
                if i==2 then cam.solid=false end
                mod.OnCoreTick(obj,1/fps);solid()
            end
            assert(requests-n==6)
            n=requests;for i=1,2*fps do mod.OnCoreTick(obj,1/fps) end
            assert(requests-n>=7 and requests-n<=8)
        end
        stop();has("exploration returns=5");has("return requests=6")
    """,
    "failed refresh releases the same camera and still shuts down navigation": """
        fight(70);run(16);protected();state=1;run(1);solid()
        cam.interrupt=true;run(1);clear();assert(files[log]:find("paused after error"))
        local n=requests;run(45);clear();assert(requests==n);stop()
    """,
}


def run(script, base):
    for forbidden in (b"DragoHorse_CensorAngles.txt", b"F9", b"UCanvasPanel", b"UIManager",
                      b"SetControlRotation", b"GetInputMouseDelta", b"WasInputKeyJustPressed"):
        if forbidden in script:
            raise ValueError(f"Unexpected menu or control dependency {forbidden!r}")
    stable.run(script, base)
    for name, scenario in CASES.items():
        state = stable.new_state(script, base)
        state.execute(ENGINE.encode())
        state.execute(scenario.encode(), name=name.encode())
        state.execute(b"assert(keyReads==0 and preferenceReads==0 and writes==0)")
    print(len(CASES), "angle measurement scenarios passed")
