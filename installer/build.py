"""Build a Windows x64 setup ZIP from a local UE4SS runtime, then test its files."""
import argparse
import hashlib
import io
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "dist"
sys.path.insert(0, str(ROOT))
import pack

NAME = pack.NAME.replace(".zip", "-Install.zip")
RUNTIME = {
    "dwmapi.dll": "21fafb3e49958e2b16721d57d5c1af3efcaaae6d91a430bb6124a67e80f5fb42",
    "UE4SS.dll": "3843d81a8280096b0de3c750eebf15507e374c250dc551cbf07e7be7acc1e2ba",
    "LICENSE": "99e1d8f8b7cb68e8b2313380ae3b0c8115e39dfbc443fcf21fd67ab74ce1d57e",
}


def local(path):
    if not path.is_absolute() or path.resolve() != path or path.is_symlink() or not path.is_relative_to(ROOT):
        raise ValueError(f"Unexpected project path {path}")
    return path


def compile_setup(work, test):
    sdk = subprocess.check_output(["dotnet", "--list-sdks"], text=True).splitlines()
    version, base = sdk[-1].rstrip("]").split(" [")
    compiler = Path(base) / version / "Roslyn/bincore/csc.dll"
    fx = Path(os.environ["WINDIR"]) / "Microsoft.NET/Framework64/v4.0.30319"
    refs = ["mscorlib", "System", "System.Core", "System.Windows.Forms", "System.Drawing"]
    exe = local(work / ("SetupTests.exe" if test else "Setup.exe"))
    command = ["dotnet", str(compiler), "/nologo", "/deterministic+", "/nostdlib+", "/noconfig",
               "/platform:x64", "/optimize+", "/warnaserror+", f"/pathmap:{ROOT}=src",
               *(f"/r:{fx / name}.dll" for name in refs), f"/out:{exe}",
               str(local(ROOT / "installer/Setup.cs"))]
    if test:
        command.extend(["/target:exe", "/main:SetupTests", str(local(ROOT / "installer/SetupTests.cs"))])
    else:
        command.append("/target:winexe")
    subprocess.run(command, cwd=work, check=True)
    return exe


def build(runtime, old_zip, preview, game):
    local(DIST).mkdir(exist_ok=True)
    files = {"README.txt": local(ROOT / "installer/README.txt").read_bytes(),
             "LICENSE.txt": local(ROOT / "LICENSE").read_bytes(),
             "Files/ue4ss/UE4SS-settings.ini": local(ROOT / "installer/UE4SS-settings.ini").read_bytes(),
             "Files/ue4ss/Mods/mods.txt": b"CameraUnlock : 0\r\n"}
    for name, digest in RUNTIME.items():
        data = (runtime / name).read_bytes()
        if hashlib.sha256(data).hexdigest() != digest:
            raise ValueError(f"Unexpected UE4SS 4.0.0 runtime file {name}")
        files[("Files/" if name == "dwmapi.dll" else "Files/ue4ss/") + name] = data
    with zipfile.ZipFile(io.BytesIO(pack.package())) as portable:
        for name in portable.namelist():
            if name.startswith("FadeToggle/"):
                files["Files/ue4ss/Mods/" + name] = portable.read(name)

    with tempfile.TemporaryDirectory(prefix="setup-", dir=DIST) as temp:
        work = local(Path(temp))
        files["Setup.exe"] = compile_setup(work, False).read_bytes()
        bundle = pack.archive_bytes(files)
        with zipfile.ZipFile(io.BytesIO(bundle)) as archive:
            for name in files:
                if not name.startswith("Files/"):
                    continue
                path = local(work / name)
                path.parent.mkdir(parents=True, exist_ok=True)
                with path.open("xb") as f:
                    f.write(archive.read(name))
        tests = compile_setup(work, True)
        command = [tests, work / "Files", work / "sandbox"]
        if old_zip:
            old = local(work / "previous.lua")
            with zipfile.ZipFile(old_zip) as previous, old.open("xb") as stream:
                stream.write(previous.read("FadeToggle/Scripts/main.lua"))
            command.append(old)
        env = dict(os.environ, TOGGLE_PREVIEW="1" if preview else "0",
                   TOGGLE_CHECK_GAME=str(game.resolve()) if game else "")
        subprocess.run(command, cwd=work, env=env, check=True)
        if preview:
            local(DIST / "setup-preview.png").write_bytes(local(work / "sandbox/preview.png").read_bytes())
    pack.publish(NAME, bundle)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runtime", required=True, type=Path, help="Local UE4SS 4.0.0 files")
    parser.add_argument("--upgrade-from", type=Path, help="Original v0.1.0 script ZIP for upgrade tests")
    parser.add_argument("--preview", action="store_true", help="Render the setup window offline")
    parser.add_argument("--check-game", type=Path, help="Optional read-only game folder check")
    args = parser.parse_args()
    build(args.runtime.resolve(), args.upgrade_from, args.preview, args.check_game)
