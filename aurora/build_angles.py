"""Build either Aurora edition with the same tested fade driver."""
from argparse import ArgumentParser
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from urllib.request import urlopen
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

import build as stable
from test_angles import run

HERE, DIST = stable.HERE, stable.DIST
VERSION = "0.3.0"
NAME = f"SilverPalace-CensorToggle-Aurora-v{VERSION}"
UNLOCKED = f"SilverPalace-CensorToggle-Unlocked-Angles-Aurora-v{VERSION}"
STEM = "pakchunk0-CameraUnlock-WindowsClient_99_P"
PAK = STEM + ".pak"
MARKER = "SilverPalace/Content/Bureau/CameraUnlock.txt"
NAV = stable.MOUNT + stable.NAV
DEP = stable.MOUNT + stable.DEPENDENCY
SOURCE_SHA = "101987ae7ab523b835934b71eb8d16c8467f0d880623efe565d08e93f23899e0"
ENTRY_SHA = "39b34b86809cc2d5aecd96091c45a4c9515a1ad6b2e6545d0bcc428120354391"
RELEASE_URL = "https://github.com/MurasakiYou/silver-palace-bureau/releases/download/v1.0.0/"
MANUAL = "Silver-Palace-Bureau-mods-manual-install.zip"
MANUAL_SHA = "d0c22dce91d71d027f3aba3b5f8126692dd2060a72a3daa749ae6524a2b44d07"
# Upstream release-manifests/1.0.0/camera-unlock/build/SHA256SUMS.json
CAMERA = {
    ".pak": (594, "00a60a6e605ca10f559c429104895ae533beca87af984237dd1c269475ede7d7"),
    ".ucas": (6970151, "4d18a2c1a29b01fd7a5415fc1cc800a6de8935683c9f3a505d648b4b1a63005c"),
    ".utoc": (5419, "199e32ce8a1ab8855c50693837825c24ba151fcdcf1722668f5ce4b8d9b952bd"),
}
require, safe = stable.require, stable.safe


def verify(data, ext):
    length, digest = CAMERA[ext]
    require(len(data) == length and sha256(data).hexdigest() == digest,
            f"Camera component mismatch {ext}")
    return data


def camera_files(path):
    if path:
        data = stable.pinned(path, MANUAL_SHA)
    else:
        with urlopen(RELEASE_URL + MANUAL, timeout=30) as reply:
            data = reply.read(4781646)
    require(sha256(data).hexdigest() == MANUAL_SHA, "Unexpected manual release")
    with ZipFile(BytesIO(data)) as archive:
        return {ext: verify(archive.read("camera-unlock/build/" + STEM + ext), ext)
                for ext in CAMERA}


def compose(fade):
    require(sha256(fade).hexdigest() == ENTRY_SHA and fade.rstrip().endswith(b"\nreturn Nav"),
            "Unexpected 0.2.2 entry")
    # Keep 0.2.2 reproducible. Compose the same new driver for both editions.
    code = fade.rstrip().removesuffix(b"return Nav").replace(
        b"Censor Toggle Aurora 0.2.2", f"Censor Toggle Aurora {VERSION}".encode())
    tick = code.index(b"local function tick(self, dt)")
    guard = code.index(b"    if not self.CurPlayerPos", tick)
    owner = code.index(b"    local handoff = ", guard)
    crowd = code.index(b'    stage = "solid requested"', owner)
    fight = (HERE / "CombatFade.lua").read_text(encoding="utf-8").encode()
    code = (code[:tick] + fight + b"\n" + code[tick:guard] + b"""
    local mode = fadeMode(self, w, pc, current, cam, dt)
    if not mode then return suspend("paused") end
""" + code[owner:crowd] + b"""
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


def build(repak, source, manual, check=False, *, standard):
    require((stable.ROOT / ".git").exists() and HERE.name == "aurora", "Unexpected project")
    stable.pinned(repak, stable.REPAK_SHA)
    data = stable.pinned(source, SOURCE_SHA)
    pitch = {} if standard else camera_files(manual)
    pak_name = stable.PAK if standard else PAK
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
        require(code.count(f'"Censor Toggle Aurora {VERSION}"'.encode()) == 2,
                "Both status headers must match the release version")
        run(code, base)

        payloads = {NAV: code, DEP: base}
        meta = {**stable.META, "Version": VERSION}
        if not standard:
            # Retain the upstream camera basename, marker and both data files.
            marker_pak = safe(root / "marker.pak")
            marker_pak.write_bytes(pitch[".pak"])
            marker = contents(marker_pak, [MARKER])[MARKER]
            require(marker == b"Camera pitch limits widened to +/-89.9 degrees", "Unknown marker")
            payloads[MARKER] = marker
            meta.update(Name="Censor Toggle + Unlocked Angles",
                        Author="DragoHorse + Murasaki (camera configs and navigation)")
        stage = safe(root / "files")
        for name, payload in payloads.items():
            dest = safe(stage / name)
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(payload)
        pak = safe(root / pak_name)
        cli("pack", "--version", "V11", "--mount-point", "../../../", stage, pak)
        guide = stable.ROOT / "README.md" if standard else HERE / "ANGLES.md"
        files = {pak_name: pak.read_bytes(),
                 "mod.json": (json.dumps(meta, indent=2) + "\n").encode(),
                 "README.md": guide.read_text(encoding="utf-8").encode(),
                 "LICENSE.txt": original.read("LICENSE.txt"),
                 "LICENSE-Murasaki.txt": original.read("LICENSE-Murasaki.txt")}
        if not standard:
            files.update({STEM + ext: pitch[ext] for ext in (".utoc", ".ucas")})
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
                    stable.PAK, "mod.json", "README.md", "LICENSE.txt", "LICENSE-Murasaki.txt"
                }, "Standard edition must not contain camera overrides")
            else:
                for ext in (".ucas", ".utoc"):
                    verify(archive.read(STEM + ext), ext)
            run(got[NAV], got[DEP])
        result = buf.getvalue()
    path = safe(DIST / ((NAME if standard else UNLOCKED) + ".zip"))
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
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--standard", action="store_true", help="Keep the original camera limits")
    group.add_argument("--manual", type=Path, help="Local copy of the Bureau v1.0.0 manual ZIP")
    group.add_argument("--fetch-camera", action="store_true", help="Read the pinned manual ZIP in memory")
    parser.add_argument("--check", action="store_true", help="Verify without retaining output")
    args = parser.parse_args()
    build(args.repak.absolute(), args.source.absolute(), args.manual, args.check, standard=args.standard)
