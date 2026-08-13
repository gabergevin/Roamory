# PyInstaller specification. Build on Windows from the repository root.
from PyInstaller.utils.hooks import collect_data_files
from pathlib import Path
import os

datas = collect_data_files("phototrips", includes=["static/*", "data/geonames/*"])
exiftool_root = Path(os.environ.get("ROAMORY_EXIFTOOL_ROOT", Path(SPECPATH).parent / "tools" / "exiftool" / "exiftool-13.59_64"))
if exiftool_root.is_dir():
    datas += [(str(path), str(Path("exiftool") / path.relative_to(exiftool_root).parent)) for path in exiftool_root.rglob("*") if path.is_file()]
a = Analysis(["desktop_entry.py"], pathex=["../src"], datas=datas, hiddenimports=["webview"], noarchive=False)
pyz = PYZ(a.pure)
exe = EXE(pyz, a.scripts, [], exclude_binaries=True, name="Roamory", debug=False, bootloader_ignore_signals=False, strip=False, upx=False, console=False)
coll = COLLECT(exe, a.binaries, a.datas, strip=False, upx=False, name="Roamory")
