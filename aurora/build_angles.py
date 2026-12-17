"""Build the separate, private F9 angle preview from a verified 0.2.2 distribution."""
from argparse import ArgumentParser
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

import build as stable
from test_angles import run

HERE, DIST = stable.HERE, stable.DIST
VERSION = "0.3.0-preview1"
NAME = f"SilverPalace-CensorToggle-Aurora-v{VERSION}"
PAK = "pakchunk0-DragoHorseCensorAngles-WindowsClient_99_P.pak"
SOURCE_SHA = "101987ae7ab523b835934b71eb8d16c8467f0d880623efe565d08e93f23899e0"
ENTRY_SHA = "39b34b86809cc2d5aecd96091c45a4c9515a1ad6b2e6545d0bcc428120354391"
require, safe = stable.require, stable.safe


def compose(fade):
    require(sha256(fade).hexdigest() == ENTRY_SHA and fade.rstrip().endswith(b"\nreturn Nav"),
            "Unexpected 0.2.2 entry")
    code = fade.rstrip().removesuffix(b"return Nav").replace(
        b"Censor Toggle Aurora 0.2.2", b"Censor Toggle Aurora 0.3.0 preview 1")
    code = code.replace(b"control=Aurora only", b"control=Aurora only (fade), F9 (angles)")
    code += b"\ndo\n"
    for src, name in [("AngleMenu.lua", "menuModule"), ("Angles.lua", "angleModule")]:
        data = (HERE / src).read_text(encoding="utf-8").encode()
        code += f"local function {name}()\n".encode() + data + b"\nend\n"
    return code + b"""
local api={field=field,call=call,size=size,item=item,cls=cls,className=className,
           world=function() return world end,write=write}
local frame,finish=angleModule()(api,menuModule()(api))
local update,stop=Nav.OnCoreTick,Nav.OnUnInitialize
function Nav:OnCoreTick(dt)
    update(self,dt)
    frame(dt,stage,profile,player,pawn,camera)
end
function Nav:OnUnInitialize(...)
    pcall(finish)
    return stop(self,...)
end
end
return Nav
"""


def build(repak, source, check=False):
    require((stable.ROOT / ".git").exists() and HERE.name == "aurora", "Unexpected project")
    stable.pinned(repak, stable.REPAK_SHA)
    data = stable.pinned(source, SOURCE_SHA)
    safe(DIST).mkdir(exist_ok=True)

    def cli(*args):
        return subprocess.check_output([repak, *args], cwd=HERE, timeout=15)

    def scripts(path):
        names = [stable.MOUNT + file for file in (stable.NAV, stable.DEPENDENCY)]
        require(sorted(cli("list", path).decode().splitlines()) == sorted(names), "Unexpected PAK entries")
        return tuple(cli("get", path, name) for name in names)

    with TemporaryDirectory(prefix="angle-check-", dir=DIST) as work, ZipFile(BytesIO(data)) as original:
        root = safe(Path(work))
        reference = safe(root / "source.pak")
        reference.write_bytes(original.read(stable.PAK))
        fade, base = scripts(reference)
        require(sha256(base).hexdigest() == stable.BASE_SHA, "Dependency mismatch")
        stable.run(fade, base)
        code = compose(fade)
        run(code, base)
        stage = safe(root / "scripts")
        stage.mkdir()
        safe(stage / stable.NAV).write_bytes(code)
        safe(stage / stable.DEPENDENCY).write_bytes(base)
        pak = safe(root / PAK)
        cli("pack", "--version", "V11", "--mount-point", "../../../" + stable.MOUNT, stage, pak)
        meta = dict(stable.META, Name="Censor Toggle + Camera Angles", Version=VERSION)
        files = {PAK: pak.read_bytes(), "mod.json": (json.dumps(meta, indent=2) + "\n").encode(),
                 "README.md": (HERE / "ANGLES.md").read_text(encoding="utf-8").encode(),
                 "LICENSE.txt": original.read("LICENSE.txt"),
                 "LICENSE-Murasaki.txt": original.read("LICENSE-Murasaki.txt")}
        buf = BytesIO()
        with ZipFile(buf, "w") as archive:
            for file, payload in files.items():
                archive.writestr(ZipInfo(file), payload, compress_type=ZIP_DEFLATED)
        with ZipFile(buf) as archive:
            require(archive.testzip() is None and archive.namelist() == list(files)
                    and all(archive.read(k) == v for k, v in files.items()), "ZIP verification failed")
            check_pak = safe(root / "verify.pak")
            check_pak.write_bytes(archive.read(PAK))
            got = scripts(check_pak)
            require(got == (code, base), "Packaged Lua differs")
            run(*got)
        result = buf.getvalue()
    path = safe(DIST / (NAME + ".zip"))
    digest = sha256(result).hexdigest()
    outputs = {path: result, safe(path.with_suffix(".zip.sha256")): f"{digest}  {path.name}\n".encode()}
    if not check:
        for target, payload in outputs.items():
            require(not target.exists() or target.read_bytes() == payload,
                    f"Refusing to overwrite {target}. Increment preview number.")
        for target, payload in outputs.items():
            if not target.exists():
                with target.open("xb") as file:
                    file.write(payload)
            require(target.read_bytes() == payload, f"Failed to verify {target}")
        print(path)
    print("ZIP", digest)
    print("PAK", sha256(files[PAK]).hexdigest())


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--repak", type=Path, required=True)
    parser.add_argument("--source", type=Path, default=DIST / stable.RELEASE)
    parser.add_argument("--check", action="store_true", help="Verify without retaining output")
    args = parser.parse_args()
    build(args.repak.absolute(), args.source.absolute(), args.check)
