"""Build a selected Aurora edition with the same tested fade driver."""
from argparse import ArgumentParser
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

import build as stable
from test_close import run

HERE, DIST = stable.HERE, stable.DIST
VERSION = "0.3.4"
DRIVER = 'c1485a3bb8b99a7b2255328531582d3317def03c102669f195a34ac48d18c157'
STANDARD_PAK = "pakchunk0-DragoHorseCensorRemover-WindowsClient_99_P.pak"
NAME = f"SilverPalace-CensorRemover-Aurora-v{VERSION}"
UNLOCKED = f"SilverPalace-CensorRemover-Centered-Unlocked-Angles-Aurora-v{VERSION}"
ORIGINAL = f"SilverPalace-CensorRemover-Original-Framing-Unlocked-Angles-Aurora-v{VERSION}"
STEM = "pakchunk0-CameraUnlock-WindowsClient_99_P"
PAK = STEM + ".pak"
MARKER = "SilverPalace/Content/Bureau/CameraUnlock.txt"
NAV = stable.MOUNT + stable.NAV
DEP = stable.MOUNT + stable.DEPENDENCY
SOURCE_SHA = "101987ae7ab523b835934b71eb8d16c8467f0d880623efe565d08e93f23899e0"
ENTRY_SHA = "39b34b86809cc2d5aecd96091c45a4c9515a1ad6b2e6545d0bcc428120354391"
require, safe = stable.require, stable.safe


def compose_observe(fade):
    require(sha256(fade).hexdigest() == ENTRY_SHA and fade.rstrip().endswith(b"\nreturn Nav"),
            "Unexpected 0.2.2 entry")
    # Keep 0.2.2 reproducible. Compose the same new driver for both editions.
    code = fade.rstrip().removesuffix(b"return Nav").replace(
        b"Censor Toggle Aurora 0.2.2", b"Censor Toggle Aurora 0.3.1")
    tick = code.index(b"local function tick(self, dt)")
    guard = code.index(b"    if not self.CurPlayerPos", tick)
    owner = code.index(b"    local handoff = ", guard)
    crowd = code.index(b'    stage = "solid requested"', owner)
    fight = (HERE / "CombatFade.lua").read_text(encoding="utf-8").encode()
    observe = (HERE / "ObserveFade.lua").read_text(encoding="utf-8").encode()
    gate = b"local function fadeMode("
    require(fight.count(gate) == 1, "Missing fade gate")
    fight = fight.replace(gate, observe + b"\n" + gate)
    writer = code.index(b"    if elapsed >= nextCamera then", owner)
    code = (code[:tick] + fight + b"\n" + code[tick:guard] + b"""
    local mode = fadeMode(self, w, pc, current, cam, dt)
    if not mode then return suspend("paused") end
""" + code[owner:writer] + b"""    if mode == "observe" then
        enterObserve()
    elseif stage == observeStage then
        nextCamera = 0
    end
""" + code[writer:crowd] + b"""
    if mode == "observe" then return markObserve() end
    if mode == "combat" then
        profile, evidence = "combat", "fight state and player tilt"
        stage = "combat solid requested"
        return
    end
""" + code[crowd:])
    code += b"\ndo\nlocal function observer()\n"
    code += (HERE / "Angles.lua").read_text(encoding="utf-8").encode()
    return code + b"""
end
local frame,finish=observer()({call=call,field=field,className=className,write=write,
    pitch=readPitch,combat=combat})
local update,stop=Nav.OnCoreTick,Nav.OnUnInitialize
function Nav:OnCoreTick(dt)
    update(self,dt)
    frame(dt,stage,profile,player,pawn)
end
function Nav:OnUnInitialize(...)
    pcall(finish)
    return stop(self,...)
end
end
return Nav
"""


def compose(fade):
    driver = compose_observe(fade)
    require(sha256(driver).hexdigest() == DRIVER, 'Unexpected v0.3.1 driver')
    module = HERE / 'PhotoFade.lua'
    require(module.is_file() and module.resolve() == module, 'Invalid photo module')
    code = driver.decode()

    def once(old, new):
        nonlocal code
        require(code.count(old) == 1, 'Expected one insertion point for ' + old[:50])
        code = code.replace(old, new)

    label = 'Censor Toggle Aurora 0.3.1'
    require(code.count(label) == 2, 'Missing status headers')
    code = code.replace(label, 'Censor Remover Aurora ' + VERSION)
    diagnostics = HERE / 'FightReadout.lua'
    require(diagnostics.is_file() and diagnostics.resolve() == diagnostics, 'Invalid combat readout')
    gate = 'local function fadeMode(self, w, pc, current, cam, dt)'
    once(gate, diagnostics.read_text(encoding="utf-8").strip() + '\n\n' + gate)
    report = '    combat.last = ok and why or "combat check unavailable"'
    once(report, report + '\n    if ok then traceLowAngle(why) end')
    status = 'local function status(force)'
    once(status, '''local origin = {}
local background = {holds=0, check="unseen", state="unseen"}
local photo = {starts=0, handoffs=0, handoff="unseen", wait="unseen", check="unseen", gap="none", state="unseen",
    frozen="unseen", frozenStarts=0,
    signal="unseen", coverage="none"}
''' + status)
    once('"NPC parts=" .. (next(meshes) and "adjusted" or "unchanged")',
         '''"NPC parts=" .. (next(meshes) and "adjusted" or "unchanged"),
        "photo starts=" .. photo.starts, "photo check=" .. photo.check,
        "photo gap=" .. photo.gap, "photo state=" .. photo.state,
        "photo signal=" .. photo.signal, "photo coverage=" .. photo.coverage,
        "photo handoffs=" .. photo.handoffs, "photo handoff=" .. photo.handoff,
        "last photo wait=" .. photo.wait,
        ("photo interruptions=%d first %s last %s resumed %d"):format(
            photo.drops or 0, photo.firstDrop or "none", photo.lastDrop or "none", photo.resumed or 0),
        "frozen check=" .. photo.frozen, "frozen starts=" .. photo.frozenStarts,
        ("frozen close=retained %d last %dms"):format(photo.closeCount or 0, photo.closeMs or 0),
        "cursor holds=" .. background.holds, "cursor state=" .. background.state,
        "cursor check=" .. background.check''')

    # A detached camera has no character contact axis. Keep the existing
    # camera radius adjustment and skip all player and horse contact writes.
    once('local function pedestrians()\n    local ok, mode, source = pcall(detectProfile)',
         '''local function pedestrians(photoView)
    local ok, mode, source
    if photoView then source = "photo lens"
    else ok, mode, source = pcall(detectProfile) end''')
    once('    local d, v = distance2(p, center), distance2(p, eye)',
         '''    local v = distance2(p, eye)
    if not center then
        if v > 1600^2 then return end
        if record then record.walking = movement(a, record, p) end
        if v <= 320^2 then return v, "camera" end
        return 3000000 + v
    end
    local d = distance2(p, center)''')
    # Reserve one of the 48 position reads for verifying the frozen pawn.
    once('local last = math.min(crowd.index + 23, #crowd.list)',
         '''local batch = not center and photo.frozen == "active" and 23 or 24
        local last = math.min(crowd.index + batch - 1, #crowd.list)''')
    once('''local function nearby()
    local center = pawn:K2_GetActorLocation()
    local eye = player.PlayerCameraManager:GetCameraLocation()
    if distance2(center, eye) > 1000^2 then return end''',
         '''local function nearby(eye)
    local center
    if not eye then
        center = pawn:K2_GetActorLocation()
        local manager = player.PlayerCameraManager
        eye = manager:GetCameraLocation()
        -- Reuse the normal proximity sample. No additional frame polling,
        -- persistent locations, player identifiers or key reads.
        if origin.actor ~= pawn or not origin.at or elapsed - origin.at > 0.35 then
            origin.moved = nil
        elseif distance2(center, origin.body) >= 1 then
            origin.moved = elapsed
        end
        origin.actor, origin.body = pawn, origin.body or {}
        origin.body.X, origin.body.Y, origin.body.Z = center.X, center.Y, center.Z
        origin.manager, origin.cam, origin.at = manager, camera, elapsed
        origin.X, origin.Y, origin.Z = eye.X, eye.Y, eye.Z
        if distance2(center, eye) > 1000^2 then return end
    end''')
    tick = 'local function tick(self, dt)'
    once(tick, module.read_text(encoding='utf-8') + '\n' + tick)
    once('    update(self,dt)\n    frame(dt,stage,profile,player,pawn)',
         '''    if dt >= 0 and dt < 0.001 then
        local ok, delta = pcall(photoDelta, dt)
        if ok then dt = delta end
    elseif slowUI then
        slowUI, lastReal = false, nil
    end
    update(self,dt)
    frame(dt,stage,profile,player,pawn)''')
    hook = '    local mode = fadeMode(self, w, pc, current, cam, dt)'
    once(hook, hook + '''
    mode = cursorMode(mode, w, pc, current, cam)
    if handlePhoto(mode, self, w, pc, current, cam, dt) then return end''')
    once('    player, lastWorld, lastFoot = nil, nil, nil',
         '    clearLensHistory()\n    player, lastWorld, lastFoot = nil, nil, nil')
    once('        local inspecting = stage == observeStage',
         '''        if stage == photoStage then return reset("photo") end
        local inspecting = stage == observeStage''')
    once('            "combat starts="..combat.starts, "last combat exit="..combat.cut,',
         '            "combat starts="..combat.starts, "last combat exit="..combat.cut,\n            lowAngleReport(),')
    seat = HERE / "SeatFade.lua"
    require(seat.is_file() and seat.resolve() == seat, "Invalid seat module")
    tick = 'local function tick(self, dt)'
    once(tick, seat.read_text(encoding="utf-8").strip() + '\n' + tick + '\n    seatSolid=false')
    once('    if not mode then return suspend("paused") end', """    if not mode and stage=="paused" and (combat.gate=="other world state"
        or (combat.gate=="cursor" and background.state=="other" and w==world and pc==player
            and current==pawn and cam==camera))
        and not opening and not detached and not holdingCursor and dt<=.35 and seatGate then
        local ok,allowed=pcall(seatGate,w,pc,current,cam,combat.gate=="cursor")
        if ok and allowed then mode="seated" end
    end
    if not mode then return suspend("paused") end""")
    once('    if mode == "observe" then return markObserve() end', """    if mode=="seated" then
        stage,seatSolid="paused",true
        return
    end
    if mode == "observe" then return markObserve() end""")
    return code.encode()


def build(repak, source, check=False, *, standard, original_angles=False):
    require((stable.ROOT / ".git").exists() and HERE.name == "aurora", "Unexpected project")
    require(not (standard and original_angles), "Choose one camera edition")
    stable.pinned(repak, stable.REPAK_SHA)
    data = stable.pinned(source, SOURCE_SHA)
    if not standard:
        from camera_presets import indoor_variant, published, variant
        from test_camera_presets import verify, verify_indoor, verify_original, reject_bad_sources
        stock = published()
        if original_angles:
            pitch = {STEM+ext: stock[STEM+ext] for ext in (".utoc", ".ucas")}
            verify_original(pitch)
        else:
            centered = variant(stock)
            reject_bad_sources()
            verify(centered)
            pitch = indoor_variant(centered)
            verify_indoor(centered, pitch)
    pak_name = STANDARD_PAK if standard else PAK
    safe(DIST).mkdir(exist_ok=True)

    def cli(*args):
        return subprocess.check_output([repak, *args], cwd=HERE, timeout=15)

    def contents(pak, names):
        require(sorted(cli("list", pak).decode().splitlines()) == sorted(names),
                "Unexpected PAK entries")
        return {k: cli("get", pak, k) for k in names}

    with TemporaryDirectory(prefix="angle-check-", dir=DIST) as work, ZipFile(BytesIO(data)) as original:
        root = safe(Path(work))
        reference = safe(root / "source.pak")
        reference.write_bytes(original.read(stable.PAK))
        fade = contents(reference, [NAV, DEP])
        base = fade[DEP]
        require(sha256(base).hexdigest() == stable.BASE_SHA, "Dependency mismatch")
        stable.run(fade[NAV], base)
        code = compose(fade[NAV])
        require(code.count(f'"Censor Remover Aurora {VERSION}"'.encode()) == 2,
                "Both status headers must match the release version")
        run(code, base)

        payloads = {NAV: code, DEP: base}
        meta = {**stable.META, "Name": "Censor Remover - Standard", "Version": VERSION}
        if not standard:
            # Retain the upstream camera basename, marker and both data files.
            marker_pak = safe(root / "marker.pak")
            marker_pak.write_bytes(stock[PAK])
            # The published v0.3.0 archive also contains its earlier scripts.
            previous = contents(marker_pak, [MARKER, NAV, DEP])
            require(previous[DEP] == base, "Previous navigation dependency mismatch")
            marker = previous[MARKER]
            require(marker == b"Camera pitch limits widened to +/-89.9 degrees", "Unknown marker")
            payloads[MARKER] = marker
            framing = "Original Framing" if original_angles else "Centered"
            meta.update(Name=f"Censor Remover - {framing} + Unlocked Angles",
                        Author="DragoHorse + Murasaki (camera configs and navigation)")
        stage = safe(root / "files")
        for name, payload in payloads.items():
            dest = safe(stage / name)
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(payload)
        pak = safe(root / pak_name)
        cli("pack", "--version", "V11", "--mount-point", "../../../", stage, pak)
        guide = HERE / "STANDARD-v0.3.4.md" if standard else HERE / "ANGLES.md"
        if original_angles:
            guide = HERE / "ORIGINAL-ANGLES.md"
        files = {pak_name: pak.read_bytes(),
                 "mod.json": (json.dumps(meta, indent=2) + "\n").encode(),
                 "README.md": guide.read_text(encoding="utf-8").encode(),
                 "LICENSE.txt": original.read("LICENSE.txt"),
                 "LICENSE-Murasaki.txt": original.read("LICENSE-Murasaki.txt")}
        if not standard:
            files.update(pitch)
        buf = BytesIO()
        with ZipFile(buf, "w") as archive:
            for file, payload in files.items():
                archive.writestr(ZipInfo(file), payload, compress_type=ZIP_DEFLATED)
        with ZipFile(buf) as archive:
            require(archive.testzip() is None and archive.namelist() == list(files)
                    and all(archive.read(k) == v for k, v in files.items()), "ZIP verification failed")
            check_pak = safe(root / "verify.pak")
            check_pak.write_bytes(archive.read(pak_name))
            got = contents(check_pak, payloads)
            require(got == payloads, "Packaged Lua or marker differs")
            if standard:
                require(set(got) == {NAV, DEP} and set(archive.namelist()) == {
                    STANDARD_PAK, "mod.json", "README.md", "LICENSE.txt", "LICENSE-Murasaki.txt"
                }, "Standard edition must not contain camera overrides")
            elif original_angles:
                verify_original({key: archive.read(key) for key in pitch})
            else:
                verify_indoor(centered, {key: archive.read(key) for key in pitch})
            run(got[NAV], got[DEP])
        result = buf.getvalue()
    filename = NAME if standard else ORIGINAL if original_angles else UNLOCKED
    path = safe(DIST / (filename + ".zip"))
    digest = sha256(result).hexdigest()
    outputs = {path: result, safe(path.with_suffix(".zip.sha256")): f"{digest}  {path.name}\n".encode()}
    if not check:
        for target, payload in outputs.items():
            require(not target.exists() or target.read_bytes() == payload,
                    f"Refusing to overwrite {target}. Increment the version first.")
        for target, payload in outputs.items():
            if not target.exists():
                with target.open("xb") as file:
                    file.write(payload)
            require(target.read_bytes() == payload, f"Failed to verify {target}")
        print(path)
    print("ZIP", digest)
    print("PAK", sha256(files[pak_name]).hexdigest())


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--repak", type=Path, required=True)
    parser.add_argument("--source", type=Path, default=DIST / stable.RELEASE)
    parser.add_argument("--check", action="store_true", help="Validate without saving the release")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--standard", action="store_true", help="Keep the original camera limits")
    group.add_argument("--centered", action="store_true", help="Center the unlocked camera presets")
    group.add_argument("--original-angles", action="store_true", help="Widen tilt and retain original framing")
    args = parser.parse_args()
    build(args.repak.absolute(), args.source.absolute(), args.check, standard=args.standard,
          original_angles=args.original_angles)
