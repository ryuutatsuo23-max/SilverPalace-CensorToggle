"""Exercise the actual combined Aurora entry with simulated game objects."""
import test_observe as observe

angles = observe.angles
CHECK = b'assert(keyReads==0 and preferenceReads==0 and writes==0)'

SETUP = b"""
setupRegistry()
UE.EWorldState.EWS_UISystem=3
UE.EWorldState.EWS_Focus=4
UE.EWorldState.EWS_Dialogue=9
localGuy=pc.Pawn
subject=makeActor(1700,"ASceneNPCActor")
actors={subject,scenery}
eye=1100
function manager:GetCameraLocation() return pos(eye) end
photoProxy={bPhotoCameraActive=false}
function cam:GetPhotoDummyCameraProxy() return photoProxy end
function enter()
    pc.Pawn=nil
    state=3
    photoProxy.bPhotoCameraActive=true
end
function leave()
    pc.Pawn=localGuy
    state=1
    obj.CurPlayerPos=pos(12)
    photoProxy.bPhotoCameraActive=false
    eye=-300
    run(1);solid()
end
function status(line) assert(files[log]:find(line,1,true),files[log]) end
function covered()
    assert(cam.solid and cfg.CameraHideCheckRadius==1 and cfg.CollisionFadeRatio==0.25)
    assert(subject.mesh.DitherByCameraOption==2 and scenery.mesh.writes==0)
end
function unheld()
    clear()
    assert(subject.mesh.DitherByCameraOption==0)
end
function closeView(mounted)
    cam.GetPhotoDummyCameraProxy=nil
    eye=175;subject.location=190
    if mounted then
        cfg.HorseCollisionFadeRadius=240
        ride();localGuy=pc.Pawn
    end
    run(245);solid()
    assert(subject.mesh.DitherByCameraOption==2)
    if mounted then assert(cfg.HorseCollisionFadeRadius==1) end
end
-- Replay the counter visit with a character that remains available through
-- the UI transition. Start far enough away to have no mesh to hand over.
function counter(walk)
    cam.GetPhotoDummyCameraProxy=nil
    subject.location=570;eye=-180
    run(245);solid()
    if walk then
        for i=1,30 do
            localGuy.location=localGuy.location+3;eye=eye+3;run(1)
        end
    end
    assert(subject.mesh.DitherByCameraOption==0)
    state=3;pc.bShowMouseCursor=true
end
function approach(x)
    local step=(x-eye)/60
    for i=1,60 do eye=eye+step;run(1) end
end
-- Catch even a restore followed by a rewrite within a single frame.
function continuous()
    local writer,count=cam.SetIgnoreDither,subject.mesh.writes
    local drops=0
    function cam:SetIgnoreDither(on,r)
        if not on then drops=drops+1 end
        return writer(self,on,r)
    end
    return function()
        assert(cam.solid and cfg.CameraHideCheckRadius==1 and drops==0)
        assert(subject.mesh.DitherByCameraOption==2 and subject.mesh.writes==count)
    end
end
function widget(name)
    local panel=makeActor(0);panel.label=name
    function panel:GetOwningPlayer() return self.owner or pc end
    function panel:IsInViewport() return not self.detached end
    function panel:IsVisible() return not self.hidden end
    UE.UUserWidget={StaticClass=function() return "Widget" end}
    scans=0
    UE.UWidgetBlueprintLibrary={GetAllWidgetsOfClass=function(owner,all,kind,top)
        assert(owner==pc and all==nil and kind=="Widget" and top==true)
        scans=scans+1;return array({panel})
    end}
    return panel
end
run(2);solid()
"""

CASES = {
    'cursor hidden during lens travel, then Esc and a second ordinary photo start': """
        counter(true);run(75);unheld()
        pc.bShowMouseCursor=false;approach(550);run(150);covered()
        status("frozen check=active");status("frozen starts=1")
        pc.bShowMouseCursor=true;run(15);covered()
        pc.bShowMouseCursor=false;leave();run(135);solid()
        enter();run(30);approach(535);run(150);covered()
        status("photo signal=detached movement");status("photo starts=2")
        status("frozen starts=1");leave();stop();unheld()
    """,
    'previous walking cannot arm another UI after returning to idle gameplay': """
        counter(true);run(120);approach(535);run(145);covered()
        pc.bShowMouseCursor=false;leave();counter(false)
        run(120);approach(540);run(140);unheld()
        status("frozen starts=1");status("frozen check=no freeze evidence");stop()
    """,
    'new frozen view keeps the original query budget even with a crowded room': """
        counter(true)
        -- Put the subject first in distance order. Only eight can be held.
        for i=1,380 do actors[#actors+1]=makeActor(570+i,"ASceneNPCActor") end
        run(125);unheld();checkInterval=true;peak=0;local calls=lookups
        approach(565);run(235);covered()
        assert(peak<=48 and lookups-calls<=11)
        local count=0
        for _,actor in ipairs(actors) do
            if actor.mesh.DitherByCameraOption==2 then count=count+1 end
        end
        assert(count<=8);stop();unheld()
    """,
    'walking start at the restaurant, nearby worker, second frozen NPC and return': """
        local diner=makeActor(1540,"ASceneNPCActor")
        actors={subject,diner,scenery}
        counter(true);run(150);unheld()
        local calls=lookups
        run(240);unheld();assert(calls==lookups)
        checkInterval=true;approach(535);run(150);covered()
        status("photo gap=none");status("photo signal=walking freeze")
        status("frozen check=active");status("frozen starts=1");has("state=photo")
        approach(1530);run(150);assert(cam.solid and diner.mesh.DitherByCameraOption==2)
        assert(subject.mesh.DitherByCameraOption==0 and scenery.mesh.writes==0)
        checkInterval=false;pc.bShowMouseCursor=false;leave()
        assert(diner.mesh.DitherByCameraOption==0);run(135);has("state=foot")
        pc.bShowMouseCursor=true;run(135);solid();status("cursor check=retained")
        stop();unheld()
    """,
    'paused lens with no recent walking sample and explicit pause ends': """
        counter(false)
        paused=true
        function UE.UGameplayStatics.IsGamePaused(w) assert(w==world);return paused end
        run(100);unheld();approach(560);run(150);covered()
        status("photo signal=paused lens");paused=false;run(6);unheld()
        run(135);status("frozen starts=1");stop()
    """,
    'paused scene with zero or tiny game delta uses only the UI callback clock': """
        for _,dt in ipairs({0,0.00001}) do
            counter(false)
            function UE.UGameplayStatics.GetRealTimeSeconds(w) assert(w==world);return now end
            for i=1,230 do
                if i>=61 and i<=120 then eye=eye+12 end
                now=now+1/60;mod.OnCoreTick(obj,dt)
            end
            covered();status("photo signal=paused lens");has("fade gate=photo")
            pc.bShowMouseCursor=false;leave();run(150);solid()
        end
        stop();unheld();status("frozen starts=2")
    """,
    'dilated camera and absent real clock retain NPC coverage': """
        counter(false)
        function UE.UGameplayStatics.GetGlobalTimeDilation(w) return 0.001 end
        run(75);unheld();approach(525);run(150);covered()
        for i=1,300 do mod.OnCoreTick(obj,0) end
        covered();status("photo signal=paused lens")
        stop();unheld()
    """,
    'new photo session works when screen or flag confirms a retained pawn': """
        counter(false);local panel=widget("UMG_PhotoMain_PC_C")
        eye=550;run(150);covered();status("photo signal=retained photo screen")
        panel.hidden=true;run(1);unheld()
        pc.bShowMouseCursor=false;leave();counter(false)
        cam.bPhotoCameraActive=true;eye=560;run(150);covered()
        status("photo signal=retained camera flag");cam.bPhotoCameraActive=false
        run(1);unheld();stop();status("frozen starts=2")
    """,
    'walking into a map, inventory or gallery cannot borrow frozen detection': """
        for _,id in ipairs({"UMG_WorldMap_PC_C","UMG_Map_C","UMG_Inventory_C","UMG_PhotoGallery_C"}) do
            counter(true);widget(id)
            function UE.UGameplayStatics.IsGamePaused() return true end
            run(90);approach(555);run(150);unheld()
            status("frozen starts=0");status("frozen check=other panel")
            pc.bShowMouseCursor=false;leave()
        end
        stop()
    """,
    'unconfirmed UI cannot use a cut, FOV zoom, ordinary camera travel or a moving body': """
        counter(false);run(100);approach(540);run(150);unheld()
        pc.bShowMouseCursor=false;leave()
        counter(true);run(100);eye=550;run(60)
        for i=1,50 do fov=90-i;run(1) end
        run(150);unheld()
        for i=1,90 do localGuy.location=localGuy.location+4;eye=eye-3;run(1) end
        run(150);unheld();stop();status("photo starts=0")
    """,
    'pending frozen UI probes are bounded, inactive flags and Alt-Tab cannot admit them': """
        counter(true);widget("UMG_Menu_C");local calls=lookups
        run(1200);assert(scans<=2 and lookups==calls);unheld()
        cam.bPhotoCameraActive=false;approach(555);run(125);unheld()
        cam.bPhotoCameraActive=nil;state=1;run(140);unheld()
        stop();status("photo starts=0")
    """,
    'frozen photo exits on dialogue, aiming, Observe, cutscenes, owner or scene changes': """
        for _,key in ipairs({"dialogue","cinematic","aim","observe","controller","manager",
            "target","player","world","far","timing","combat","movement","flag"}) do
            counter(true);run(70);approach(550);run(12);covered()
            local before=world
            if key=="dialogue" then cam.bDialogueCameraActive=true
            elseif key=="cinematic" then pc.bCinematicMode=true
            elseif key=="aim" then aiming=true
            elseif key=="observe" then observe=true
            elseif key=="controller" then remote=true
            elseif key=="manager" then manager.gone=true
            elseif key=="target" then target.label="DialogueCamera"
            elseif key=="player" then pc.Pawn=makePawn(99)
            elseif key=="world" then world={}
            elseif key=="far" then eye=9000
            elseif key=="combat" then state=2
            elseif key=="movement" then localGuy.location=localGuy.location+20
            elseif key=="flag" then cam.bPhotoCameraActive=false end
            if key=="timing" then mod.OnCoreTick(obj,0.55) else run(key=="movement" and 6 or 1) end
            unheld()
            cam.bDialogueCameraActive=false;pc.bCinematicMode=false;aiming=false;observe=false
            remote=false;manager.gone=false;target.label="SPCameraManagerProxyActor";world=before
            localGuy.location=12;cam.bPhotoCameraActive=nil;pc.bShowMouseCursor=false;leave()
        end
        stop();status("frozen starts=14")
    """,
    'Preview 3 timeout replay, nine frames in the UI before the pawn detaches': """
        closeView();local check=continuous()
        pc.bShowMouseCursor=true;state=3
        for i=1,9 do run(1);check() end
        enter()
        for i=1,36 do eye=175-i*2;run(1);check() end
        covered();run(135);check()
        status("photo starts=1");status("photo handoffs=1")
        status("last photo wait=retained UI 150ms lens 133ms")
        pc.bShowMouseCursor=false;leave();stop();unheld()
    """,
    'delayed lens after delayed UI has its own budget on foot and mounted': """
        local count=0
        for _,mounted in ipairs({false,true}) do
            closeView(mounted)
            for _,rate in ipairs({15,30,60,120,144,240}) do
                local check=continuous()
                local calls,looked,written=requests,lookups,subject.mesh.writes
                local function tick()
                    now=now+1/rate
                    mod.OnCoreTick(obj,1/rate)
                    check()
                end
                pc.bShowMouseCursor=true;state=3
                for i=1,math.floor(rate*0.45) do tick() end
                enter()
                for i=1,math.floor(rate*0.37) do tick() end
                assert(requests==calls and lookups==looked and subject.mesh.writes==written)
                if mounted then fov=83 else eye=135 end
                tick();covered()
                count=count+1
                pc.bShowMouseCursor=false;leave();eye=175;fov=90;run(245);solid()
            end
        end
        stop();unheld();assert(count==12);status("photo handoffs=12")
    """,
    'slow pullback after detachment alone, no UI lead-in': """
        closeView();local check=continuous()
        enter();run(21);check();eye=130;run(1);check();covered()
        stop();unheld();status("last photo wait=retained UI 0ms lens 350ms")
    """,
    'dialogue or a cinematic cancels in either extended interval': """
        for _,phase in ipairs({"UI","lens"}) do
            for _,interrupt in ipairs({"dialogue","cinematic","combat","observe","focus"}) do
                closeView();pc.bShowMouseCursor=true;state=3
                run(20);solid()
                if phase=="lens" then enter();run(21);solid() end
                if interrupt=="dialogue" then cam.bDialogueCameraActive=true
                elseif interrupt=="cinematic" then pc.bCinematicMode=true
                elseif interrupt=="combat" then state=2
                elseif interrupt=="observe" then observe=true
                else state=4 end
                eye=120;run(1);unheld();run(5);unheld()
                cam.bDialogueCameraActive=false;pc.bCinematicMode=false
                observe=false;pc.bShowMouseCursor=false;leave()
            end
        end
        stop();status("photo starts=0");status("last photo wait=cancelled")
    """,
    'normal cursor return cancels UI wait and retains background gameplay': """
        closeView();local check=continuous()
        pc.bShowMouseCursor=true;state=3;run(18);check()
        state=1;run(140);check();solid()
        status("last photo wait=cancelled");status("cursor check=retained")
        pc.bShowMouseCursor=false;run(5);check()
        enter();run(4);eye=123;run(145);check();covered()
        status("photo handoffs=1");status("last photo wait=retained UI 0ms")
        stop();unheld()
    """,
    'an invalid owner or explicit rejection stops the extended wait immediately': """
        for _,why in ipairs({"manager","controller","inactive","timing","foreign target"}) do
            closeView();pc.bShowMouseCursor=true;state=3;run(20);solid()
            local label=target.label
            if why=="manager" then manager.gone=true
            elseif why=="controller" then remote=true
            elseif why=="inactive" then cam.bPhotoCameraActive=false
            elseif why=="foreign target" then target.label="DialogueCamera" end
            if why=="timing" then mod.OnCoreTick(obj,0.5) else run(1) end
            unheld();manager.gone=false;remote=false;cam.bPhotoCameraActive=nil
            target.label=label;pc.bShowMouseCursor=false;leave()
        end
        stop();status("photo starts=0");status("photo handoffs=0")
    """,
    'settling and waiting for movement share a fixed deadline after detachment': """
        closeView();state=3;pc.bShowMouseCursor=true;run(24)
        enter();run(25);solid();run(5);unheld()
        eye=110;run(150);covered()
        status("photo handoffs=0");status("photo handoff=fresh")
        status("last photo wait=expired UI 400ms lens ")
        stop();unheld()
    """,
    'two hands-off auto zooms from a close NPC, no camera or mesh release': """
        closeView()
        for i=1,2 do
            local check=continuous()
            enter()
            for frame=1,36 do
                eye=175-frame*2;run(1);check()
            end
            covered();run(135);check()
            status("photo starts="..i);status("photo handoffs="..i)
            status("photo handoff=retained");status("photo signal=detached movement")
            leave();eye=175;run(245);solid()
            assert(subject.mesh.DitherByCameraOption==2)
        end
        stop();unheld()
    """,
    'cursor before detachment and mounted zoom preserve coverage and release contact': """
        closeView(true)
        local check=continuous()
        pc.bShowMouseCursor=true;state=3
        for i=1,4 do run(1);check() end
        enter()
        for i=1,28 do fov=90-i;run(1);check() end
        covered();assert(cfg.HorseCollisionFadeRadius==240)
        run(135);status("photo handoff=retained");status("photo signal=detached zoom")
        pc.bShowMouseCursor=false;leave();run(140);status("view=mount")
        stop();unheld();assert(cfg.HorseCollisionFadeRadius==240)
    """,
    'live handoff at different tick rates keeps the query cadence': """
        for _,rate in ipairs({15,30,60,120,144,240}) do
            closeView()
            local check=continuous()
            enter();checkInterval=true
            for i=1,rate do
                now=now+1/rate;eye=175-110*i/rate
                mod.OnCoreTick(obj,1/rate);check()
            end
            covered();checkInterval=false;leave()
        end
        stop();status("photo handoffs=6");unheld()
    """,
    'same camera with explicit confirmation never cycles mesh ownership': """
        closeView();local check=continuous()
        function cam:GetPhotoDummyCameraProxy() return photoProxy end
        enter();run(1);covered();check()
        run(135);status("photo handoff=direct");status("photo handoffs=0")
        stop();unheld()
    """,
    'inactive flag and normal map with no movement cannot start photo mode': """
        closeView();state=3;pc.bShowMouseCursor=true
        local calls,looked,written=requests,lookups,subject.mesh.writes
        run(29);solid();assert(requests==calls and lookups==looked and subject.mesh.writes==written)
        run(4);unheld();run(135);status("photo starts=0")
        status("last photo wait=expired UI ");status("ms lens 0ms")
        state=1;pc.bShowMouseCursor=false;run(245);solid()
        enter();cam.bPhotoCameraActive=false;run(1);unheld()
        stop();status("photo starts=0")
    """,
    'still UI times out without new claims and later camera movement works': """
        closeView()
        local calls,looked,written=requests,lookups,subject.mesh.writes
        enter();run(26);solid()
        assert(requests==calls and lookups==looked and subject.mesh.writes==written)
        run(4);unheld();run(135);status("photo handoff=expired");status("photo starts=0")
        eye=152;run(135);covered()
        status("photo handoff=fresh");status("photo handoffs=0");stop();unheld()
    """,
    'cancel on dialogue, cinematic, combat, Observe and focus before confirming': """
        for _,event in ipairs({"dialogue","cinematic","combat","observe","focus","unknown"}) do
            closeView();enter();run(2);solid()
            if event=="dialogue" then cam.bDialogueCameraActive=true
            elseif event=="cinematic" then pc.bCinematicMode=true
            elseif event=="combat" then state=2
            elseif event=="observe" then observe=true
            elseif event=="focus" then state=4
            else state=99 end
            eye=120;run(1);unheld()
            pc.bCinematicMode=false;cam.bDialogueCameraActive=false;observe=false
            state=3;run(24);eye=90;run(24);unheld()
            leave()
        end
        stop();status("photo starts=0");status("photo handoffs=0")
    """,
    'release immediately on invalid timing, bad owner or lens during the wait': """
        for _,event in ipairs({"timing","foreign","manager","world","lens","flag","scene"}) do
            closeView();enter();run(2);solid()
            local original=world
            if event=="foreign" then remote=true
            elseif event=="manager" then manager.gone=true
            elseif event=="world" then world={}
            elseif event=="lens" then eye=0/0
            elseif event=="flag" then cam.bPhotoCameraActive=false
            elseif event=="scene" then eye=9200 end
            if event=="timing" then mod.OnCoreTick(obj,0.6) else run(1) end
            unheld();world=original;remote=false;manager.gone=false;cam.bPhotoCameraActive=nil
            leave()
        end
        stop();status("photo starts=0")
    """,
    'background gameplay before F6 and after Esc still holds the same view': """
        closeView();local check=continuous()
        pc.bShowMouseCursor=true;run(135);check();status("cursor check=retained")
        pc.bShowMouseCursor=false;run(2);enter();run(2);check()
        eye=120;run(135);covered();check()
        leave();eye=175;run(245);solid()
        pc.bShowMouseCursor=true;run(135);solid();status("cursor holds=2")
        status("photo handoffs=1");stop();unheld()
    """,
    'no re-claim of a mesh or radius changed by another owner while waiting': """
        closeView();enter();run(2);solid()
        subject.mesh.DitherByCameraOption=1;cfg.CameraHideCheckRadius=77
        eye=150;run(150)
        status("photo handoff=retained")
        assert(subject.mesh.DitherByCameraOption==1 and cfg.CameraHideCheckRadius==77)
        stop();assert(subject.mesh.DitherByCameraOption==1 and cfg.CameraHideCheckRadius==77)
    """,
    'shutdown during opening restores everything once': """
        closeView();enter();run(2);solid()
        local writes=subject.mesh.writes
        stop();unheld();assert(subject.mesh.writes==writes+1)
    """,
    'short UI cursor handoff before F6 detaches, no write in the transition': """
        cam.GetPhotoDummyCameraProxy=nil
        state=3;pc.bShowMouseCursor=true;run(12);unheld()
        enter();run(180);unheld();eye=1680;run(12);covered()
        pc.bShowMouseCursor=false;leave()
    """,
    'open map cannot lend a stale camera sample to a later menu': """
        cam.GetPhotoDummyCameraProxy=nil
        state=3;pc.bShowMouseCursor=true;run(180);unheld()
        enter();run(30);eye=1680;run(140);unheld()
        status("photo starts=0");status("photo check=no handoff")
    """,
    'mounted background hold, resume, nearby rider, map, Observe and return': """
        eye=195;subject.location=190;ride();run(245);solid()
        assert(subject.mesh.DitherByCameraOption==2)
        pc.bShowMouseCursor=true;run(135);solid();status("view=mount")
        status("cursor check=retained");assert(subject.mesh.DitherByCameraOption==2)
        state=3;run(10);unheld();pc.bShowMouseCursor=false;state=1;run(30);solid()
        fov=65;observe=true;run(140);protected();has("last observe=requested profile=mount")
        observe=false;run(1);solid();stop()
    """,
    'live F6 signature, no proxy, still then move in and back, exit and resume': """
        enter();cam.GetPhotoDummyCameraProxy=nil
        run(315);unheld();status("photo check=waiting for movement")
        status("photo gap=pawn");status("photo state=UI");status("photo starts=0")
        eye=1102;run(15);unheld()
        eye=1300;run(16);assert(cam.solid and subject.mesh.writes==0)
        eye=1580;run(150);covered()
        has("state=photo");has("fade gate=photo");status("photo signal=detached movement")
        status("photo coverage=nearby mesh");status("photo starts=1")
        eye=1100;run(12);assert(subject.mesh.DitherByCameraOption==0)
        eye=1700;run(12);covered();leave();run(135);solid();has("fade gate=exploration")
        assert(subject.mesh.DitherByCameraOption==0);stop()
    """,
    'photo zoom without travel, missing proxy, local player not possessed': """
        enter();cam.GetPhotoDummyCameraProxy=nil;eye=1520;pc.bShowMouseCursor=true
        run(140);unheld();fov=56;run(140);covered()
        status("photo signal=detached zoom");pc.bShowMouseCursor=false;leave()
    """,
    'cursor held on the same gameplay camera keeps player and NPC without a release': """
        -- Wait through the initial long-arm backoff and the SceneNPCActor pass.
        eye=175;subject.location=190;run(245);solid()
        assert(subject.mesh.DitherByCameraOption==2)
        local writes=subject.mesh.writes
        local writer=cam.SetIgnoreDither
        function cam:SetIgnoreDither(on,r) assert(on);return writer(self,on,r) end
        pc.bShowMouseCursor=true;run(1);solid();run(240);solid()
        has("fade gate=exploration cursor");status("cursor holds=1")
        status("cursor check=retained");status("cursor state=normal")
        assert(subject.mesh.DitherByCameraOption==2 and subject.mesh.writes==writes)
        pc.bShowMouseCursor=false;run(140);solid();has("fade gate=exploration")
        assert(subject.mesh.writes==writes)
        cam.SetIgnoreDither=writer;stop();unheld()
    """,
    'background updates survive slow frames and end at a normal map transition': """
        eye=175;subject.location=190;run(245)
        pc.bShowMouseCursor=true;mod.OnCoreTick(obj,0.5);solid()
        assert(subject.mesh.DitherByCameraOption==2)
        state=3;run(1);unheld();run(140);status("cursor state=UI");has("fade gate=cursor")
        state=1;run(30);unheld()
        pc.bShowMouseCursor=false;run(1);solid()
    """,
    'camera handoff and special lenses stop cursor retention': """
        eye=175;subject.location=190;run(245);pc.bShowMouseCursor=true;run(2);solid()
        local old=target
        target=makeActor(2);target.label="DialogueCamera";run(1);unheld()
        pc.bShowMouseCursor=false;target=old;run(10);solid()
        pc.bShowMouseCursor=true;fov=32;run(1);unheld()
        pc.bShowMouseCursor=false;fov=90;run(20);solid()
        pc.bShowMouseCursor=true;pc.Pawn=makePawn(85);run(1);unheld()
    """,
    'cursor retention is restricted to exploration and the existing owner': """
        for _,id in ipairs({2,3,4,9,99}) do
            pc.bShowMouseCursor=true;run(1);solid()
            state=id;run(1);unheld()
            pc.bShowMouseCursor=false;state=1;run(20);solid()
        end
        for _,key in ipairs({"aiming","observe","remote"}) do
            pc.bShowMouseCursor=true;run(1);solid()
            _G[key]=true;run(1);unheld()
            _G[key]=false;pc.bShowMouseCursor=false;run(20);solid()
        end
        pc.bCinematicMode=true;pc.bShowMouseCursor=true;run(1);unheld()
    """,
    'no fallback on a generic map, in dialogue or during combat, including camera motion': """
        cam.GetPhotoDummyCameraProxy=nil;state=3;run(25);eye=1640;run(25);unheld()
        leave()
        for _,id in ipairs({1,2,4,9,99}) do
            enter();state=id;eye=1150;run(25);eye=1600;run(30);unheld();leave()
        end
        enter();pc.bCinematicMode=true;run(25);eye=1630;run(30);unheld()
    """,
    'detached camera from other scene or manager cannot inherit photo permission': """
        enter();cam.GetPhotoDummyCameraProxy=nil;run(30)
        eye=1670;run(12);covered()
        eye=9000;run(1);unheld();eye=1680;run(25);unheld()
        leave();run(12);enter();run(20)
        pc.PlayerCameraManager={IsValid=function()return true end,
            GetCameraLocation=function()return pos(1670)end, GetFOVAngle=function()return 80 end}
        run(25);unheld()
    """,
    'direct inactive flag wins over a moving lens and resets the previous detection': """
        enter();cam.GetPhotoDummyCameraProxy=nil;run(25);eye=1630;run(25);covered()
        cam.bPhotoCameraActive=false;run(1);unheld()
        eye=1650;run(30);unheld()
    """,
    'temporary player loss alone while opening a non-camera screen never edits NPCs': """
        cam.GetPhotoDummyCameraProxy=nil;enter();eye=1700
        run(240);unheld();status("photo starts=0")
        state=9;run(45);state=3;run(60);eye=1650;run(140);unheld()
        status("photo starts=0");leave()
    """,
    'detached lens motion remains local to each F6 visit': """
        cam.GetPhotoDummyCameraProxy=nil
        for i=1,3 do
            enter();run(30);unheld();eye=1630;run(140);covered()
            status("photo starts="..i);leave();run(30);solid()
        end
        stop()
    """,
    'F6 from farther away, lens approaches twice without pawn, exit, world map': """
        enter();run(150)
        assert(cam.solid and subject.mesh.writes==0)
        has("state=photo");has("fade gate=photo");has("observe starts=0")
        eye=1580;run(12);covered()
        eye=1100;run(12);assert(subject.mesh.DitherByCameraOption==0)
        eye=1700;run(140);covered()
        status("photo gap=pawn");status("photo signal=photo proxy");status("photo starts=1")
        status("photo coverage=nearby mesh");status("photo state=UI")
        leave();assert(subject.mesh.DitherByCameraOption==0)
        state=3;pc.bShowMouseCursor=true;run(130);unheld();has("fade gate=cursor")
        state=1;pc.bShowMouseCursor=false;run(140);solid();has("fade gate=exploration")
        status("photo starts=1");stop()
    """,
    'navigation position missing, proxy belongs to camera core': """
        enter();pc.Pawn=localGuy;obj.CurPlayerPos=nil;state=1;eye=1640
        cam.GetPhotoDummyCameraProxy=nil
        cam.CoreModule={GetPhotoDummyCameraProxy=function()return photoProxy end}
        run(145);covered();status("photo gap=navigation");leave()
    """,
    'local photo screen when flag is unavailable, stop on detachment': """
        enter();eye=1680;cam.GetPhotoDummyCameraProxy=nil
        local w=widget("UMG_PhotoMain_PC_C")
        run(180);covered();assert(scans==1);status("photo signal=photo screen")
        w.detached=true;run(1);unheld();run(125);assert(scans<=5);leave()
    """,
    'active flag is required even if a cached photo widget exists': """
        enter();eye=1660;photoProxy.bPhotoCameraActive=false
        widget("UMG_PhotoMain_PC_C");run(180);unheld();assert(scans==0)
        status("photo check=inactive");leave()
    """,
    'empty pawn and cursor alone do not enable anything': """
        pc.Pawn=nil;cam.GetPhotoDummyCameraProxy=nil
        pc.bShowMouseCursor=true;run(130);unheld()
        pc.bShowMouseCursor=false;run(130);unheld()
        status("photo check=unconfirmed");status("photo starts=0");leave()
    """,
    'gallery, hidden or foreign widget is insufficient': """
        enter();cam.GetPhotoDummyCameraProxy=nil
        local w=widget("UMG_PhotoGallery_C");run(135);unheld()
        w.label="UMG_Photo_C";w.hidden=true;run(135);unheld()
        w.hidden=false;w.owner={};run(135);unheld()
        assert(scans<=7);leave()
    """,
    'photo probe throws and recovery continues on foot': """
        enter();cam.GetPhotoDummyCameraProxy=function()error("not bound")end
        run(150);unheld();status("photo check=waiting for movement")
        leave();run(145);status("camera=solid requested")
    """,
    'foreign controller, missing controller or changed world': """
        enter();eye=1650;run(8);covered()
        remote=true;run(1);unheld();remote=false;run(20);covered()
        local controller=UE.UGameplayStatics.GetPlayerController
        UE.UGameplayStatics.GetPlayerController=function()end;run(1);unheld()
        UE.UGameplayStatics.GetPlayerController=controller
        world={};run(20);unheld()
    """,
    'combat, dialogue, unknown state and cinematic always release': """
        enter();eye=1650;run(8);covered()
        for _,id in ipairs({2,9,99}) do state=id;run(20);unheld() end
        state=3;pc.bCinematicMode=true;run(20);unheld()
        pc.bCinematicMode=false;observe=true;run(20);unheld()
        observe=false;run(20);covered();leave()
        observe=true;fov=60;run(2);protected();observe=false
        fight(89);run(20);protected()
    """,
    'valid pawn at UI transition, aim and alt-tab priority': """
        enter();pc.Pawn=localGuy;eye=1680;run(20);covered()
        aiming=true;run(1);unheld();aiming=false;run(20);covered()
        pc.bShowMouseCursor=true;run(1);unheld()
        pc.bShowMouseCursor=false;leave()
    """,
    'bad lens or timing gap relinquishes edits': """
        enter();eye=1580;run(10);covered();eye=0/0;run(1);unheld()
        eye=1690;run(20);covered();mod.OnCoreTick(obj,0.6);unheld()
        run(20);covered();manager.gone=true;run(1);unheld()
        manager.gone=false;leave()
    """,
    'moving pedestrians near the lens, no changes to hidden parts or scenery': """
        enter();eye=1640;walker.location=1660;other.location=1620
        other.mesh.bHiddenInGame=true;scenery.location=1620
        local remotePlayer=makeActor(1620,"ASceneNPCActor");remotePlayer.player=true
        actors={subject,walker,other,scenery,remotePlayer}
        run(150);covered();assert(walker.mesh.DitherByCameraOption==2)
        assert(other.mesh.writes==0 and remotePlayer.mesh.writes==0)
        walker.location=3000;run(12);assert(walker.mesh.DitherByCameraOption==0)
        stop();unheld()
    """,
    'bounded work on a busy street and foreign mesh ownership': """
        for i=1,380 do actors[#actors+1]=makeActor(1700+i,"ASceneNPCActor") end
        enter();eye=1700;checkInterval=true;run(315);covered()
        assert(peak<=48 and lookups<=11)
        local changed=0
        for _,a in ipairs(actors) do if a.mesh.writes>0 then changed=changed+1 end end
        assert(changed<=8)
        subject.mesh.DitherByCameraOption=1
        cfg.CameraHideCheckRadius=77
        stop();assert(subject.mesh.DitherByCameraOption==1 and cfg.CameraHideCheckRadius==77)
    """,
    'photo write rejection leaves normal play recoverable': """
        enter();eye=1680;cam.interrupt=true;run(1);unheld()
        leave();run(145);status("camera=solid requested");stop()
    """,
    'mounted exit restores exploration profile and Observe': """
        ride();run(145);solid();localGuy=pc.Pawn
        enter();eye=1640;run(12);covered()
        leave();run(145);status("view=mount")
        fov=65;observe=true;run(140);protected();has("last observe=requested profile=mount")
    """,
}


def run(code, dependency):
    observe.run(code, dependency)
    for name, script in CASES.items():
        state = angles.stable.new_state(code, dependency)
        state.execute(angles.ENGINE.encode())
        state.execute(SETUP)
        state.execute(script.encode(), name=name.encode())
        state.execute(CHECK)
    print(len(CASES), 'photo scenarios passed')
