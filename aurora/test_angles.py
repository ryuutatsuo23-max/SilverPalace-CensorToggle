"""Lua 5.4 gameplay, ownership and UI scenarios for the standalone angle preview."""
import test_aurora as stable

# Count all mod-owned input and files independently of the original fade fixture.
# Any attempted access to an old hotkey or preference still fails its assertions.
LAYER = r"""
local input,read,write=pc.IsInputKeyDown,_SP.LoadManager.LoadFileToString,_SP.LoadManager.SaveStringToFile
anglePath,diag="DragoHorse_CensorAngles.txt","DragoHorse_AnglesStatus.txt"
saves,diagWrites,angleReads,unexpected,checks=0,0,0,0,0
function pc:IsInputKeyDown(k)
    if not ({F9=true,Down=true,Up=true,Left=true,Right=true,End=true})[k.KeyName] then
        unexpected=unexpected+1
        return input(self,k)
    end
    checks=checks+1
    return keys[k.KeyName]==true
end
function _SP.LoadManager:LoadFileToString(path,tag,dir)
    if path==anglePath then
        assert(tag=="DragoHorse_CensorAngles" and dir==1)
        angleReads=angleReads+1
        if badRead then error("missing read") end
        return files[path]
    end
    return read(self,path,tag,dir)
end
function _SP.LoadManager:SaveStringToFile(path,text,dir)
    assert(dir==1)
    if path==anglePath then saves=saves+1
    elseif path==diag then diagWrites=diagWrites+1
    else return write(self,path,text,dir) end
    if noSave then return false end
    files[path]=text
    return true
end
"""

ENGINE = r"""
local function valid(self) return not self.gone end
manager=pc.PlayerCameraManager
manager.IsValid=valid
manager.ViewPitchMin,manager.ViewPitchMax=-60,35
function manager:GetCameraRotation() return {Pitch=imagePitch or 0} end
function manager:GetFOVAngle() return fov or 90 end
function pc:GetControlRotation() return {Pitch=controlPitch or 0} end
target=makeActor(0);target.label="SPCameraManagerProxyActor"
function pc:GetViewTarget() return target end
function pc.Pawn:IsLocallyControlled() return not notOwned end
function pc.Pawn:IsAiming() return aiming end
function press(name) keys[name]=true;run(1);keys[name]=false;run(1) end
function open()
    press("F9")
    assert(root.child and not root.child.gone,"missing menu")
end
function lower()
    open();press("Right");press("End");run(28)
    assert(not root.child,"Apply did not close")
end
function defaults()
    open();click("Reset");click("Apply");run(28)
end
function ladder()
    local function shot() return {SpringLength=240,PitchLimit={X=-60,Y=35}} end
    return {DefaultCamera=shot(),ZoomCfg={bZoomEnabled=true,CloseCamera=shot(),MidCamera=shot()}}
end
function maps()
    explore,battle,asset,system=ladder(),ladder(),ladder(),ladder()
    local map={Num=function()return 2 end,Keys=function()return array({"Explore","Battle"})end,
        FindRef=function(self,k) if k=="Explore" then return explore else return battle end end}
    proxy={GetOwner=function()return pc.Pawn end, IsValid=valid,
        CameraEntryPointData={EPConfigs={asset}},EntryPointConfigMap=map}
    pc.Pawn.CameraProxyComponent=proxy
    cam.EntryPointConfigMap={system}
    pc.Pawn.label="SPCharacter"
end

UE.ESlateVisibility={Visible=1,HitTestInvisible=2,SelfHitTestInvisible=3,Collapsed=4}
UE.ETextJustify={Center=1}
UE.UWidgetLayoutLibrary={GetViewportSize=function()return {X=1920,Y=1080}end,GetViewportScale=function()return 1 end}
UE.FVector2D=function(x,y) return {X=x,Y=y} end
UE.FLinearColor=function(...)return {...}end
UE.FSlateColor=function()return {}end
for _,name in ipairs({"UCanvasPanel","UImage","UButton","UTextBlock","USlider"}) do UE[name]=name end
local function slot()
    return {SetPosition=function(self,p)self.pos=p end,SetSize=function(self,s)self.sz=s end,
        SetZOrder=function(self,z)self.z=z end}
end
root={IsValid=valid,IsA=function(self,k)return k=="UCanvasPanel"end}
function root:AddChild(panel)
    assert(not self.child);self.child=panel;panel.parent=self;return slot()
end
host={IsValid=valid,IsVisible=function()return not hidden end,RootPanel=root}
_SP.UIManager={GetUserWidgetByAssetName=function(self,n)
    if n==(altHost or "UMG_Common_BottomPlayerInfo") then return host end end}
created,removed=0,0
local function event()
    return {Add=function(self,owner,f)assert(owner==host);self.fire=function(v)f(owner,v)end end}
end
function UE.NewObject(kind,owner)
    assert(owner==host and kind)
    created=created+1
    if kind==broken then error("not bound") end
    local obj={kind=kind,Font={},OnClicked=event(),OnValueChanged=event(),children={},IsValid=valid}
    function obj:AddChild(w)
        local s=slot();w.slot=s;w.parent=self;self.children[#self.children+1]=w;return s
    end
    function obj:GetParent()return self.parent end
    function obj:IsVisible()return self.visible~=4 end
    function obj:SetVisibility(v)self.visible=v end
    function obj:SetColorAndOpacity(c)self.tint=c end
    function obj:SetText(text)self.text=text end
    function obj:SetFont(f)self.Font=f end
    function obj:SetJustification(j)self.align=j end
    function obj:SetBackgroundColor(v)self.fill=v end
    function obj:SetSliderBarColor(v) self.bar=v end
    function obj:SetSliderHandleColor(v)self.handle=v end
    function obj:SetValue(v)
        assert(v>=0 and v<=1)
        self.value=v;self.OnValueChanged.fire(v)
    end
    function obj:RemoveFromParent()
        self.gone=true
        if self.parent==root then root.child=nil;removed=removed+1 end
    end
    return obj
end
function button(label)
    local x
    for _,w in ipairs(root.child.children) do
        if w.text==label then x=w.slot.pos.X
        elseif x and w.slot.pos.X==x and w.kind=="UButton" then return w.OnClicked.fire end
    end
    error("missing "..label)
end
function click(label)button(label)();run(1)end
function slide(index,t)
    for _,w in ipairs(root.child.children) do
        if w.kind=="USlider" then
            index=index-1
            if index==0 then w.OnValueChanged.fire(t);run(1);return end
        end
    end
    error("no slider")
end
function stock()assert(manager.ViewPitchMin==-60 and manager.ViewPitchMax==35)end
function checkNoFault()
    assert(files[diag] and not files[diag]:find("after error") and not files[diag]:find("restore failed"),files[diag])
end
"""

CASES = {
    "no mutation at startup, held F9 ignored, no repeated allocations or log spam": """
        keys.F9=true;run(600);stock();solid()
        assert(created==0 and angleReads==1 and saves==0 and diagWrites<=3 and checks==600)
        keys.F9=false;run(1);open();local n=created;run(45);assert(n==created)
        press("F9");assert(not root.child and removed==1 and saves==0);stock()
    """,
    "lower only changes upward limit and resets even when applied with Alt held": """
        run(40);lower()
        assert(manager.ViewPitchMin==-60 and manager.ViewPitchMax==65 and saves==1)
        assert(files[anglePath]=="v1 lower 65 60");solid()
        open();pc.bShowMouseCursor=true;run(1);stock();clear();assert(root.child)
        click("Reset");click("Apply");pc.bShowMouseCursor=false;run(40);stock();solid()
        assert(files[anglePath]=="v1 default 35 60")
    """,
    "custom both directions and cancel including stale dispatch": """
        run(30);open();slide(1,1);slide(2,1);local stale=button("Apply")
        stock();click("Close");open();stale();run(1);assert(saves==0);stock()
        slide(1,1);slide(2,1);click("Apply");run(60)
        assert(manager.ViewPitchMin==-89 and manager.ViewPitchMax==89 and saves==1)
        pauseGame();stock();clear()
        resumeGame();run(32);assert(manager.ViewPitchMax==89)
        defaults();stock()
    """,
    "arrows and button fallback without USlider or primary host": """
        broken="USlider";altHost="UMG_Navigation_TrackPanel";run(30);open()
        press("Down");press("Right");press("Down");press("Right");press("Up")
        click("+");press("End");run(30)
        assert(files[anglePath]=="v1 custom 37 61",files[anglePath])
        assert(manager.ViewPitchMax==37 and manager.ViewPitchMin==-61)
    """,
    "persistent selection and mounted view across owner switch": """
        files[anglePath]="v1 custom 68 75";run(45)
        assert(manager.ViewPitchMax==68 and manager.ViewPitchMin==-75)
        open();pc.Pawn=makePawn(67);run(1);stock();assert(not root.child)
        run(38);assert(manager.ViewPitchMax==68);solid()
        assert(mod.OnUnInitialize(obj,17)==29 and ended==17);stock();clear()
        assert(angleReads==1 and saves==0)
    """,
    "invalid preference fails closed": """
        files[anglePath]="v1 custom 99 50";run(130);stock();solid();assert(saves==0)
    """,
    "save failure is session-only": """
        noSave=true;badRead=true;run(36);lower();assert(manager.ViewPitchMax==65)
        noSave=false;run(160);assert(files[diag]:find("save unconfirmed"));solid()
    """,
    "wide game range is never reduced": """
        manager.ViewPitchMin=-89.9;manager.ViewPitchMax=89.9
        run(35);lower();defaults()
        assert(manager.ViewPitchMin==-89.9 and manager.ViewPitchMax==89.9)
    """,
    "manager takeover releases other axis and does not fight": """
        files[anglePath]="v1 custom 80 75";run(50)
        manager.ViewPitchMax=49;run(230)
        assert(manager.ViewPitchMin==-60 and manager.ViewPitchMax==49)
        assert(files[diag]:find("backed off"));pauseGame();assert(manager.ViewPitchMax==49)
    """,
    "scripted views, other pawns, aiming, combat and ownership": """
        run(40);lower()
        local old=target
        target=makeActor(0);run(40);stock()
        target=pc.Pawn;run(40);assert(manager.ViewPitchMax==65)
        aiming=true;run(1);stock();aiming=false;run(30)
        fov=48;run(1);stock();fov=90;run(30)
        state=2;run(1);stock();clear();state=1;run(30)
        pc.bCinematicMode=true;run(1);stock();pc.bCinematicMode=false;run(30)
        remote=true;run(1);stock();remote=false;run(30)
        notOwned=true;run(30);stock();notOwned=false
        target=old;run(38);assert(manager.ViewPitchMax==65)
    """,
    "guarded local exploration shots and no shared defaults": """
        maps();run(30);lower()
        for _,shot in ipairs({explore.DefaultCamera,explore.ZoomCfg.MidCamera,explore.ZoomCfg.CloseCamera}) do
            assert(shot.PitchLimit.Y==65 and shot.PitchLimit.X==-60 and shot.SpringLength==240)
        end
        for _,row in ipairs({asset,system,battle}) do assert(row.DefaultCamera.PitchLimit.Y==35) end
        defaults();assert(explore.ZoomCfg.MidCamera.PitchLimit.Y==35);stock()
    """,
    "opaque maps and missing manager properties leave fading active": """
        maps();proxy.EntryPointConfigMap.FindRef=function()return {}end
        manager.ViewPitchMin=nil;manager.ViewPitchMax=nil
        run(30);lower();run(144);solid()
        assert(manager.ViewPitchMax==nil and files[diag]:find("0 visible"))
    """,
    "writable per-view bone, native replacement preserved": """
        local bone={PitchLimit={MinPitch=-50,MaxPitch=30}}
        cam.CoreModule={OriginCameraBoneInfo=bone}
        run(30);lower();assert(bone.PitchLimit.MaxPitch==65)
        bone.PitchLimit.MaxPitch=38;run(45);stock()
        assert(bone.PitchLimit.MaxPitch==38)
    """,
    "nested copy rejects readback, rollback whole request": """
        maps();proxy.EntryPointConfigMap.FindRef=function()return ladder()end
        run(30);lower();run(133);stock();solid()
        assert(files[diag]:find("write or probe rejected"))
    """,
    "setter throws halfway, other axis rolls back": """
        manager.ViewPitchMax=nil
        setmetatable(manager,{__index={ViewPitchMax=35},__newindex=function()error("read only")end})
        files[anglePath]="v1 custom 70 78";run(160);stock();solid()
        assert(files[diag]:find("write or probe rejected"))
    """,
    "menu unavailable does not change settings or break navigation": """
        _SP.UIManager=nil;run(30);press("F9");run(130);stock();solid()
        assert(files[diag]:find("no canvas") and not root.child and saves==0)
        assert(mod.OnUnInitialize(obj,17)==29 and ended==17)
    """,
    "lost HUD drops pending changes and retries": """
        run(20);open();click("Lower");hidden=true;run(1)
        assert(not root.child and saves==0);hidden=false;lower()
        assert(manager.ViewPitchMax==65);open();pauseGame();assert(not root.child);stock()
    """,
    "report distinguishes observed view and input by mode": """
        imagePitch=35;controlPitch=55;run(130);lower()
        imagePitch=58;controlPitch=64;run(145)
        imagePitch=303;controlPitch=300;run(140)
        assert(files[diag]:find("foot default observed pitch=35.0 to 35.0",1,true))
        assert(files[diag]:find("foot lower observed pitch=-57.0 to 58.0 control=-60.0 to 64.0",1,true),files[diag])
    """,
    "failed UI construction leaves no panel or camera change, retry works": """
        broken="UTextBlock";run(30);press("F9");run(133)
        assert(not root.child and files[diag]:find("UI unavailable at labels"))
        stock();solid();broken=nil;lower();assert(manager.ViewPitchMax==65)
    """,
    "invalid map binding cannot block independent camera manager controls": """
        maps()
        proxy.EntryPointConfigMap.Keys=function()return setmetatable({},{__len=function()error("missing")end})end
        run(30);lower();run(150)
        assert(manager.ViewPitchMax==65 and files[diag]:find("map API rejected"))
        assert(explore.DefaultCamera.PitchLimit.Y==35);defaults();stock()
    """,
    "switching to a new manager restores the old object before applying": """
        run(40);lower()
        local m={IsValid=manager.IsValid,GetFOVAngle=manager.GetFOVAngle,ViewPitchMax=48,ViewPitchMin=-70}
        pc.PlayerCameraManager=m;run(1);stock();assert(m.ViewPitchMax==48)
        run(40);assert(m.ViewPitchMax==65);defaults();assert(m.ViewPitchMax==48)
    """,
    "F9 remains usable without the keys table or manager and respects camera mode": """
        UE.EKeys=nil;pc.PlayerCameraManager=nil
        run(20);open();press("Right");pauseGame();assert(not root.child);clear()
        press("F9");assert(not root.child and saves==0);resumeGame();run(180)
        assert(files[diag]:find("no camera manager"));stock();solid()
    """,
    "one press per open and no held key leaking into a new view": """
        run(15);keys.F9=true;run(80);assert(root.child);keys.F9=false;run(2)
        keys.Right=true;run(120);keys.Right=false;run(2)
        press("End");run(60);assert(files[anglePath]=="v1 lower 65 60")
        pauseGame();keys.F9=true;resumeGame();run(32);assert(not root.child)
    """,
}


def run(script, base):
    for group, setup, scenarios in (("fade", LAYER, stable.CASES), ("angles", LAYER + ENGINE, CASES)):
        for name, scenario in scenarios.items():
            state = stable.new_state(script, base)
            state.execute(setup.encode())
            state.execute(scenario.encode(), name=name.encode())
            state.execute(b"assert(unexpected==0 and keyReads==0 and preferenceReads==0 and writes==0)")
            if group == "angles":
                state.execute(b"checkNoFault()")
        print(len(scenarios), group, "scenarios passed")
