"""Replay close frozen openings, interrupted photography and combat diagnostics."""
import test_photo as photo

PHOTO = """
    closeView();enter();run(10);eye=189;run(60);covered()
    local function gap()
        mod.OnCoreTick(obj,.4);unheld()
    end
"""
CASES = {
    'one long frame in a proven detached visit': PHOTO + """
        gap();run(1);unheld();run(145);covered()
        status("photo interruptions=1 first timing last timing resumed 1")
        leave();stop()
    """,
    'short lens dropout only recovers the same scene': PHOTO + """
        eye=0/0;run(1);unheld();eye=190;run(145);covered()
        status("photo interruptions=1 first no lens last no lens resumed 1")
        leave();stop()
    """,
    'positioning needs new movement after the original pawn detaches': PHOTO + """
        pc.bShowMouseCursor=true;pc.Pawn=localGuy;run(6);unheld()
        pc.Pawn=nil;run(6);unheld();eye=203;run(145);covered()
        status("resumed 1");pc.bShowMouseCursor=false;leave();stop()
    """,
    'no motion after temporary pawn return': PHOTO + """
        pc.bShowMouseCursor=true;pc.Pawn=localGuy;run(6);unheld()
        pc.Pawn=nil;run(50);unheld();eye=205;run(145);unheld()
        status("resumed 0");stop()
    """,
    'stale timing cannot rearm': PHOTO + """
        mod.OnCoreTick(obj,1.1);unheld();run(50);eye=203;run(145);unheld()
        status("resumed 0");stop()
    """,
    'a missing lens cannot extend the window': PHOTO + """
        gap();eye=0/0;run(50);eye=199;run(145);unheld()
        status("resumed 0");stop()
    """,
    'recovery does not cross exploration visits': PHOTO + """
        gap();leave();run(60);solid()
        enter();run(10);eye=201;run(150);covered()
        status("resumed 0");leave();stop()
    """,
    'panel scan at entry cannot hide a new map during a quick interruption':
        PHOTO.replace('189;run(60)', '189;run(12)') + """
        gap();widget("UMG_WorldMap_PC_C");run(150);unheld()
        assert(scans>=1 and scans<=4);status("resumed 0");stop()
    """,
    'exiting with an unresolved interruption leaves no active edits': PHOTO + """
        gap();run(1);unheld();stop();unheld()
    """,
    'one quiet minute in animated F6 needs no recovery': PHOTO + """
        run(3600);covered();status("photo starts=1");status("photo interruptions=0")
        leave();stop()
    """,
    'frozen F6 retains the separate walking detector': """
        counter(true);run(155);approach(535);run(150);covered()
        status("frozen check=active");status("photo interruptions=0")
        pc.bShowMouseCursor=false;leave();stop()
    """,
    'steep camera separates confirmed views from a 95 degree attack': """
        fight(81);run(24);protected()
        fov=95;run(3);clear();tilt=5;fov=80;run(4);clear()
        state=1;run(155);solid();stop()
        has("steep combat=peak 81.0 protected 19 settling 5 blocked 3")
        has("last special lens input 81.0 view ? fov 95.0")
    """,
    'view diverged at the low angle, no change to the fade gate': """
        fight(82);run(12);protected()
        tilt=42;control=82;run(1);clear();tilt=0;control=0;run(150);stop()
        has("blocked 1 last view diverged input 82.0 view 42.0 fov 80.0")
    """,
    'ordinary fight does not count as a steep check': """
        fight(50);run(35);protected();state=1;run(120);solid();stop()
        has("steep combat=unseen")
    """,
}

for reason, event, restore in [
    ('different world','local saved=world;world={}', 'world=saved'),
    ('cinematic','pc.bCinematicMode=true','pc.bCinematicMode=false'),
    ('dialogue','cam.bDialogueCameraActive=true','cam.bDialogueCameraActive=false'),
    ('Observe','observe=true','observe=false'),
    ('nonlocal controller','remote=true','remote=false'),
    ('different manager','pc.PlayerCameraManager=nil','pc.PlayerCameraManager=manager'),
    ('inactive flag','cam.bPhotoCameraActive=false','cam.bPhotoCameraActive=nil'),
    ('unrelated target','target.label="Map"','target.label="SPCameraManagerProxyActor"'),
    ('large camera cut','eye=1000','eye=190'),
    ('other UI state','state=9','state=3'),
]:
    CASES['no recovery after '+reason] = PHOTO + 'gap();' + event + """
        ;run(4);unheld()
    """ + restore + ';eye=202;run(150);unheld();status("resumed 0");stop()'

CONTINUITY = CASES

OPEN = """
    closeView()
    for i=1,30 do localGuy.location=localGuy.location+3;eye=eye+3;run(1) end
    local check=continuous()
    local calls,looked=requests,lookups
    state=3;pc.bShowMouseCursor=true
"""
CASES = {
    'stationary frozen opening never releases or reapplies the mesh': OPEN + """
        for i=1,300 do run(1);check() end
        covered();assert(requests==calls and lookups==looked)
        status("photo check=held close");status("frozen close=retained 1")
        status("photo starts=0");status("photo signal=walking close")
        pc.bShowMouseCursor=false;state=1;run(1);solid();check()
        run(145);solid();status("frozen check=ended");status("photo handoff=close released")
        stop();unheld()
    """,
    'one minute still then a short pan out and back': OPEN + """
        run(3600);check();covered();assert(requests==calls and lookups==looked)
        for i=1,30 do eye=eye+2;run(1);check() end
        approach(265);run(150);check();covered()
        status("frozen starts=1");status("photo handoffs=1")
        status("photo signal=walking freeze");status("frozen close=retained 1")
        pc.bShowMouseCursor=false;leave();stop();unheld()
    """,
    'same restaurant worker twice without panning': OPEN + """
        run(170);covered()
        pc.bShowMouseCursor=false;state=1;run(145);solid()
        for i=1,30 do localGuy.location=localGuy.location-3;eye=eye-3;run(1) end
        state=3;pc.bShowMouseCursor=true;run(160);check();covered()
        status("frozen close=retained 2");stop();unheld()
    """,
    'second distant NPC is only acquired after moving': OPEN + """
        local other=makeActor(1500,"ASceneNPCActor");actors={subject,other,scenery}
        run(300);covered();assert(other.mesh.writes==0 and lookups==looked)
        approach(1505);run(220)
        assert(other.mesh.DitherByCameraOption==2 and subject.mesh.DitherByCameraOption==0)
        stop();assert(other.mesh.DitherByCameraOption==0)
    """,
    'map appears during first half second': OPEN + """
        run(12);widget("UMG_WorldMap_PC_C");run(150);unheld()
        status("frozen close=retained 0");stop()
    """,
    'late inventory cancels the hold': OPEN + """
        run(180);covered();widget("UMG_Inventory_C");run(100);unheld();stop()
    """,
    'restoring an invalidated mesh never writes to the next owner': OPEN + """
        run(180);covered();local writes=subject.mesh.writes
        subject.mesh.other=scenery;run(45);clear();stop()
        assert(subject.mesh.writes==writes and scenery.mesh.writes==0)
    """,
    'detachment while the short opening is still covered': OPEN + """
        run(25);covered();enter();run(9);eye=240;run(145);covered();check()
        status("photo signal=detached movement");status("photo handoffs=1")
        pc.bShowMouseCursor=false;leave();stop();unheld()
    """,
    'right drag can hide the cursor without losing the NPC': OPEN + """
        run(150);check();pc.bShowMouseCursor=false;run(180);check()
        approach(220);run(145);covered();check();status("frozen starts=1")
        leave();stop();unheld()
    """,
    'a missing or invalid UI clock releases the original claim': OPEN + """
        run(150);covered();mod.OnCoreTick(obj,.55);unheld();stop()
    """,
    'held mesh follows neither a new world nor another visit': OPEN + """
        run(150);covered();world={};run(1);unheld();run(150);unheld();stop()
    """,
    'moving past an NPC in an unrelated menu cannot hold': OPEN + """
        for i=1,150 do localGuy.location=localGuy.location+3;run(1) end
        unheld();stop();status("frozen close=retained 0")
    """,
    'a contact behind the lens does not count as a close view': OPEN + """
        eye=690;run(160);unheld();stop();status("frozen close=retained 0")
    """,
    'no new owner when an actor starts outside the gameplay range': """
        counter(true);eye=565;run(180);unheld();stop();status("frozen close=retained 0")
    """,
    'invalidated actor is never written through during release': OPEN + """
        local writes=subject.mesh.writes
        subject.gone=true;run(160);clear();stop()
        assert(subject.mesh.writes==writes);status("frozen close=retained 0")
    """,
    'respect changes by the game to an existing mesh': OPEN + """
        run(155);covered();subject.mesh.DitherByCameraOption=1
        run(60);clear();assert(subject.mesh.DitherByCameraOption==1);stop()
    """,
    'owner moves away after opening': OPEN + """
        run(180);covered();subject.location=1900;run(45);unheld();stop()
    """,
    'transfer to explicit photo flag': OPEN + """
        run(160);covered();cam.bPhotoCameraActive=true;run(145);check();covered()
        status("frozen starts=1");cam.bPhotoCameraActive=false;run(1);unheld();stop()
    """,
    'a held key alone cannot authorize a stationary screen': """
        closeView();keys.F6=true;pc.bShowMouseCursor=true;state=3
        run(180);unheld();stop();status("frozen close=retained 0")
    """,
}

for hz in (15, 30, 60, 120, 144, 240):
    CASES[f'walking close handoff at {hz} Hz'] = OPEN + f"""
        for i=1,{hz*3} do now=now+1/{hz};mod.OnCoreTick(obj,1/{hz});check() end
        covered();assert(requests==calls and lookups==looked);stop();unheld()
    """
for panel in ('WorldMap_PC', 'Map', 'Menu', 'PauseMenu', 'PhotoAlbum', 'Inventory', 'Dialogue'):
    CASES['walking close while opening '+panel] = OPEN + f"""
        widget("UMG_{panel}_C");run(180);unheld();stop()
        status("frozen close=retained 0");status("photo starts=0")
    """
for dt in ('0', '.00001'):
    CASES['paused clock '+dt] = OPEN + """
        function UE.UGameplayStatics.GetRealTimeSeconds(w) assert(w==world);return now end
        for i=1,180 do now=now+1/60;mod.OnCoreTick(obj,"""+dt+""");check() end
        covered();stop();unheld()
    """
for condition in ['cam.bDialogueCameraActive=true', 'observe=true', 'pc.bCinematicMode=true',
                  'aiming=true','state=2','state=4','cam.bPhotoCameraActive=false','remote=true',
                  'pc.PlayerCameraManager=nil','localGuy.location=500','target.label="Other"',
                  'eye=9999','fov=0','eye=0/0','state=9','pc.Pawn=makePawn(85)']:
    CASES['held close must release on '+condition] = OPEN + """
        run(180);covered()
    """ + condition + ';run(20);unheld();stop()'


SEAT = """
    UE.EWorldState.EWS_Interactive=17
    UE.ECharacterInteractionState={SitChair=19}
    function pc.Pawn:GetVelocity()return {X=0,Y=0,Z=0} end
    observe=false;run(30);state=17;tilt=84
"""
CASES.update({
    'steep seated view survives focus and releases on level': SEAT + """
        run(120);assert(cam.solid);pc.bShowMouseCursor=true;run(60);assert(cam.solid)
        pc.bShowMouseCursor=false;tilt=12;run(5);assert(not cam.solid);stop()
    """,
    'no new request during cursor': SEAT + """
        tilt=0;run(80);pc.bShowMouseCursor=true;tilt=84;run(120);assert(not cam.solid);stop()
    """,
    'reject known non-chair interaction': SEAT + """
        pc.Pawn.CharacterInteractionState=23;run(120);assert(not cam.solid);stop()
    """,
    'chair identified independently of pitch': SEAT + """
        pc.Pawn.CharacterInteractionState=19;tilt=0;run(120);assert(cam.solid)
        pc.bCinematicMode=true;run(4);assert(not cam.solid);stop()
    """,
    'interaction getter failure': SEAT + """
        function pc.Pawn:GetCharacterInteractionState()error("failed")end
        run(120);assert(not cam.solid);stop()
    """,
    'target change while away': SEAT + """
        run(120);assert(cam.solid);pc.bShowMouseCursor=true;target=makeActor(4)
        run(30);assert(not cam.solid);stop()
    """,
})


def run(code, base):
    # Reuse the previous version's fixtures with the new expected header.
    observe = photo.observe
    original = observe.CASES
    try:
        observe.CASES = {k: v.replace("Censor Remover Aurora 0.3.2", "Censor Remover Aurora 0.3.4")
                         for k, v in original.items()}
        photo.run(code, base)
    finally:
        observe.CASES = original
    for name, script in [*CONTINUITY.items(), *CASES.items()]:
        state = photo.angles.stable.new_state(code, base)
        state.execute(photo.angles.ENGINE.encode())
        state.execute(photo.SETUP)
        state.execute(script.encode(), name=name.encode())
        state.execute(photo.CHECK)
    print(len(CONTINUITY) + len(CASES), "additional regression scenarios passed")
