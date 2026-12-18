"""Run the shared fade and camera regression suite plus Observe integration tests."""
import test_angles as angles

CASES = {
    'matching local lens on foot from a fresh start': '''
        observe=true;fov=60;tilt=89.9;run(1);protected()
        run(130);assert(lookups==0);stop()
        has("Censor Remover Aurora 0.3.2")
        has("observe foot view=89.9 to 89.9");has("foot view=? to ?")
        has("last observe=requested profile=foot fov=60.0");has("observe starts=1")
        assert(files[log]:find("camera=observe solid requested",1,true))
    ''',
    'enter and exit without an off pulse, release NPC changes then resume': '''
        tilt=15;run(140);solid();local n=lookups
        local writer=cam.SetIgnoreDither
        function cam:SetIgnoreDither(on,r) assert(on);return writer(self,on,r) end
        observe=true;fov=60;tilt=-89.9;run(1);protected();run(125);protected()
        assert(lookups==n);cam.solid=false
        observe=false;tilt=15;fov=90;run(1);solid();run(120)
        assert(lookups>n);cam.SetIgnoreDither=writer;stop()
        has("foot view=15.0 to 15.0");has("observe foot view=-89.9 to -89.9")
        has("last observe=requested profile=foot fov=60.0")
    ''',
    'mounted Observe uses attached rider, independent samples and cleanup': '''
        run(45);ride();run(80);solid()
        observe=true;fov=65;tilt=89.9;run(70);tilt=-89.9;run(70);protected()
        observe=false;fov=90;tilt=0;run(60);solid();stop()
        has("observe mount view=-89.9 to 89.9");has("mount view=0.0 to 0.0")
        has("last observe=requested profile=mount fov=65.0")
    ''',
    'Observe never carries a stale pawn target or camera': '''
        observe=true;fov=60;target=pc.Pawn;run(4);protected()
        pc.Pawn=makePawn(87);run(1);clear();target=pc.Pawn;run(1);protected()
        local old=cam;cam=makeCamera();_SP.CameraSystem=cam;run(1)
        assert(not old.solid);protected();stop();has("last observe block=other view")
    ''',
    'reject cursor, cinematic mode, dialogue and combat even at the Observe lens': '''
        observe=true;fov=60;run(5);protected()
        pc.bShowMouseCursor=true;run(1);clear();pc.bShowMouseCursor=false;run(1);protected()
        pc.bCinematicMode=true;run(1);clear();pc.bCinematicMode=false
        state=9;run(60);clear();fight(88);run(60);clear()
        state=1;fov=60;run(2);protected();stop();has("last observe block=world state")
    ''',
    'reject dialogue camera, aim and ignored player input': '''
        observe=true;fov=65;run(1);protected();local proxy=target
        target=makeActor(8);target.label="DialogueCamera";run(30);clear()
        target=proxy;aiming=true;run(1);clear();aiming=false;run(1);protected()
        function pc:IsLookInputIgnored() return true end
        run(2);clear();function pc:IsLookInputIgnored() return false end
        run(1);protected();stop();has("last observe block=look locked")
    ''',
    'Ultimate, special lens, broken lens and unknown manager': '''
        observe=true;fov=60;run(1);protected()
        fov=54.4;run(1);clear();fov=115;run(5);clear()
        fov=0/0;run(1);clear();fov=60;pc.PlayerCameraManager=nil;run(1);clear()
        pc.PlayerCameraManager=manager;manager.gone=true;run(1);clear()
        manager.gone=false;run(1);protected();stop();has("last observe block=no view")
    ''',
    'reject remote controller, unknown state and unverified owner': '''
        observe=true;remote=true;run(2);clear()
        remote=false;state=nil;run(10);clear();state=1;run(1);protected()
        pc.IsLocalController=nil;run(1);clear();stop();has("last observe block=owner")
    ''',
    'transition from Ultimate only reopens after normal gameplay resumes': '''
        fight(89);run(30);protected();fov=54.4;run(1);clear()
        observe=true;state=1;fov=60;run(20);clear();run(15);protected()
        observe=false;fov=90;run(1);solid();stop();has("last observe block=battle return")
    ''',
    'errors from optional camera methods never permanently disable exploration': '''
        observe=true;fov=60;run(4);protected()
        function pc:GetViewTarget() error("transition") end
        run(1);clear();observe=false;run(3);solid();stop()
    ''',
    'timing gap and failed output tolerate re-entry, shutdown restores the camera': '''
        observe=true;badOutput=true;fov=60;run(12);protected()
        mod.OnCoreTick(obj,0.5);clear();run(1);protected()
        badOutput=false;run(120);stop();has("last observe block=timing gap")
    ''',
    'bounded refresh cadence and no pedestrian polling or control writes': '''
        observe=true;fov=60;tilt=80;run(600);protected()
        assert(requests>=36 and requests<=41 and lookups==0 and saves<=3)
        assert(fov==60 and tilt==80 and target.label=="SPCameraManagerProxyActor")
        cam.solid=false;run(17);protected();stop()
    ''',
    'interrupted camera request restores and stops rather than retrying endlessly': '''
        run(40);solid();cam.interrupt=true;observe=true;run(1);clear()
        assert(files[log]:find("paused after error",1,true))
        local n=requests;run(90);clear();assert(requests==n);stop();has("observe starts=0")
    ''',
}


def run(code, base):
    angles.run(code, base)
    for label, script in CASES.items():
        state = angles.stable.new_state(code, base)
        state.execute(angles.ENGINE.encode())
        state.execute(script.encode(), name=label.encode())
        state.execute(b'assert(keyReads==0 and preferenceReads==0 and writes==0)')
    print(len(CASES), 'Observe scenarios passed')
