"""Build a single local Aurora ZIP. Requires Python 3.12+, Lupa and repak 0.2.3."""
from argparse import ArgumentParser
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from test_aurora import BASE, BASE_SHA, run

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
DIST = ROOT / "dist"
REPAK_SHA = "fcd538e5994b9bb833622d425ae346f4e0692f02d4b0025114a559f9b6286022"
PAK_SHA = "3090e4d498ac9aa57b94aa3b5c19b1ce093ff6ea0637154f7196a07a6cb82545"
LICENSE_SHA = "9227b8554f590d6c7326bf8c2d9255beb37c95fcfeca79d4b1e86598805fd92b"
MOUNT = "SilverPalace/Content/ScriptBytecode/PC/"
NAV = "s_CSM_N_Navigation.luac"
DEPENDENCY = BASE + ".luac"
PAK = "pakchunk0-DragoHorseCensorToggle-WindowsClient_99_P.pak"
VERSION = "0.2.2"
RELEASE = f"SilverPalace-CensorToggle-Aurora-v{VERSION}.zip"
META = {"Name": "Censor Toggle", "Version": VERSION, "Author": "DragoHorse + Murasaki (navigation)"}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def pinned(path, digest):
    path = path.absolute()
    require(path.is_file() and path.resolve() == path and not path.is_symlink(),
            f"Missing or linked build input {path}")
    data = path.read_bytes()
    require(sha256(data).hexdigest() == digest, f"Unexpected build input {path}")
    return data


def safe(path):
    require(path.is_absolute() and path.is_relative_to(DIST) and path.resolve() == path
            and not path.is_symlink() and not path.is_junction(), f"Unexpected output path {path}")
    return path


def build(repak, upstream, license_file):
    require((ROOT / ".git").exists() and HERE.name == "aurora", "Run from a Censor Toggle checkout")
    repak, upstream = repak.absolute(), upstream.absolute()
    pinned(repak, REPAK_SHA)
    pinned(upstream, PAK_SHA)
    license_text = pinned(license_file, LICENSE_SHA)
    safe(DIST).mkdir(exist_ok=True)

    def cli(*args):
        return subprocess.check_output([repak, *args], cwd=HERE, timeout=15)

    def listing(path):
        return sorted(cli("list", path).decode("utf-8").splitlines())

    require(listing(upstream) == [MOUNT + NAV], "Unexpected upstream modules")
    base = cli("get", upstream, MOUNT + NAV)
    require(sha256(base).hexdigest() == BASE_SHA, "Unexpected navigation component")
    code = (HERE / "CensorToggle.lua").read_bytes()
    code.decode("utf-8")
    require(f'"Censor Toggle Aurora {VERSION}"'.encode() in code, "Lua status version mismatch")
    run(code, base)
    with TemporaryDirectory(dir=DIST, prefix="aurora-") as tmp:
        stage = safe(Path(tmp))
        scripts = safe(stage / "scripts")
        scripts.mkdir()
        # Only one active navigation path. The second module is a private,
        # unchanged dependency, imported by the normal Lua module loader.
        safe(scripts / NAV).write_bytes(code)
        safe(scripts / DEPENDENCY).write_bytes(base)
        package = safe(stage / PAK)
        cli("pack", "--version", "V11", "--mount-point", "../../../" + MOUNT, scripts, package)
        files = {
            PAK: package.read_bytes(),
            "mod.json": (json.dumps(META, indent=2) + "\n").encode(),
            "README.md": (HERE / "STANDARD.md").read_bytes(),
            "LICENSE.txt": (ROOT / "LICENSE").read_bytes(),
            "LICENSE-Murasaki.txt": license_text,
        }
        buf = BytesIO()
        with ZipFile(buf, "w") as archive:
            for name, data in files.items():
                archive.writestr(ZipInfo(name), data, compress_type=ZIP_DEFLATED)
        with ZipFile(buf) as archive:
            require(archive.testzip() is None and archive.namelist() == list(files) and
                    all(archive.read(k) == v for k, v in files.items()), "ZIP verification failed")
            check = safe(stage / "reopened.pak")
            check.write_bytes(archive.read(PAK))
            require(listing(check) == sorted([MOUNT + NAV, MOUNT + DEPENDENCY]),
                    "PAK has unexpected modules")
            actual = cli("get", check, MOUNT + NAV)
            dep = cli("get", check, MOUNT + DEPENDENCY)
            require(actual == code and dep == base, "Packaged Lua differs from the tested code")
            run(actual, dep)
        data = buf.getvalue()
        out = safe(DIST / RELEASE)
        checksum = f"{sha256(data).hexdigest()}  {RELEASE}\n".encode("ascii")
        outputs = {out: data, safe(DIST / (RELEASE + ".sha256")): checksum}
        for path, content in outputs.items():
            require(not path.exists() or path.read_bytes() == content,
                    f"A different release file exists at {path}. Choose a new version first.")
        for path, content in outputs.items():
            if not path.exists():
                with path.open("xb") as f:
                    f.write(content)
            require(path.read_bytes() == content, f"Write failed for {path}")
        print("Verified", out)
        print("SHA256 ZIP", sha256(data).hexdigest())
        print("SHA256 PAK", sha256(files[PAK]).hexdigest())


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--repak", type=Path, required=True)
    parser.add_argument("--upstream", type=Path, required=True)
    parser.add_argument("--license", type=Path, required=True)
    args = parser.parse_args()
    build(args.repak, args.upstream, args.license)
