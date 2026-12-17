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
    "ignore cutscenes, menus, combat, camera mode, aiming and remote views": """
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
