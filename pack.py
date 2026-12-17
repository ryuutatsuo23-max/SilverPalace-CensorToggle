"""Package the public Lua mod from an explicit file list. Requires Python 3.10+."""
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parent
NAME = "SilverPalace-CensorToggle-v0.1.1.zip"
FILES = ("FadeToggle/Scripts/main.lua", "FadeToggle/Hotkey.txt", "FadeToggle/enabled.txt",
         "README.md", "LICENSE")


def package():
    files = {}
    for name in FILES:
        # Keep the original UE4SS instructions inside the legacy v0.1.1 ZIP.
        path = ROOT / ("UE4SS.md" if name == "README.md" else name)
        if path.resolve() != path or not path.is_file():
            raise ValueError(f"Expected a local file at {path}")
        files[name] = path.read_bytes()
    if files["FadeToggle/Hotkey.txt"].strip() != b"F6":
        raise ValueError("Restore the default F6 binding before packaging")
    return archive_bytes(files)


def archive_bytes(files):
    buffer = BytesIO()
    with ZipFile(buffer, "w") as archive:
        for name, data in files.items():
            entry = ZipInfo(name, (2026, 12, 16, 0, 0, 0))
            entry.create_system = 0
            entry.external_attr = 0x20
            archive.writestr(entry, data, compress_type=ZIP_DEFLATED, compresslevel=9)
    with ZipFile(buffer) as archive:
        if archive.testzip() is not None or archive.namelist() != list(files):
            raise ValueError("Archive verification failed")
        for name, data in files.items():
            if archive.read(name) != data:
                raise ValueError(f"Archive mismatch for {name}")
    return buffer.getvalue()


def publish(filename, data):
    checksum = f"{sha256(data).hexdigest()}  {filename}\n".encode("ascii")
    folder = ROOT / "dist"
    if folder.resolve() != folder:
        raise ValueError("Unexpected output directory")
    folder.mkdir(exist_ok=True)
    for name, content in ((filename, data), (filename + ".sha256", checksum)):
        target = folder / name
        if target.resolve() != target or target.is_symlink():
            raise ValueError(f"Unexpected output path {target}")
        if target.exists():
            if target.read_bytes() != content:
                raise FileExistsError(f"Move the previous build before replacing {target}")
        else:
            with target.open("xb") as output:
                output.write(content)
    print(checksum.decode().strip())


if __name__ == "__main__":
    publish(NAME, package())
