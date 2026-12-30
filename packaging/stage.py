"""Stage an isolated, private desktop runtime. Run from the source root."""

import argparse
import subprocess
import sys
from pathlib import Path
import shutil

parser = argparse.ArgumentParser()

parser.add_argument(
    "--python", type=Path, required=True, help="Unpacked embeddable CPython 3.12 x64"
)
parser.add_argument(
    "--packages",
    type=Path,
    required=True,
    help="Base and Extra directories holding Windows wheels installed with pip --target",
)
parser.add_argument("--out", type=Path, required=True)
parser.add_argument("--loader", type=Path, required=True)
parser.add_argument("--desktop", type=Path, required=True, help="Compiled Tauri shell")
parser.add_argument("--engine", type=Path, required=True)
args = parser.parse_args()
name = "PayRunMirror"
src = Path(__file__).resolve().parents[1]
dest = args.out / name
dest.mkdir(parents=True, exist_ok=False)
rt = dest / "runtime"
app = dest / "app"
app.mkdir()


def tree(folder, target):
    shutil.copytree(
        folder,
        target,
        dirs_exist_ok=True,
        ignore=shutil.ignore_patterns("__pycache__", "*.pyc", "*.pyo", "bin", ".git"),
    )


tree(args.python, rt)
(rt / "python312._pth").write_bytes(b"python312.zip\r\n.\r\n..\\app\r\npackages\r\n")
packages = rt / "packages"
tree(args.packages / "Base", packages)
extra = args.packages / "Extra"
for path in list(extra.glob("duckdb*")) + list(extra.glob("_duckdb*.pyd")):
    if path.is_dir():
        tree(path, packages / path.name)
    else:
        shutil.copy2(path, packages / path.name)
if not list(packages.glob("_duckdb*.pyd")):
    raise SystemExit("Missing Windows DuckDB extension in Extra.")

shutil.copy2(next((extra / "numpy.libs").glob("msvcp140-*.dll")), rt / "msvcp140.dll")
for f in ("server.py", "payroll.py", "analytics.py", "THIRD_PARTY.txt", "LICENSE", "Rust-dependencies.txt"):
    shutil.copy2(src / f, app / f)
tree(src / "static", app / "static")
engine = app / "target/release/payrun-engine.exe"

# Rebuild fixtures from deterministic synthetic inputs. Never ship local CSVs.

subprocess.run([sys.executable, str(src / "payroll.py")], cwd=app, check=True)
engine.parent.mkdir(parents=True)
shutil.copy2(args.engine, engine)
shutil.copy2(src / "packaging/service.py", app / "service.py")
shutil.copy2(src / "desktop/icons/icon.ico", dest / "icon.ico")
shutil.copy2(args.loader, dest / "WebView2Loader.dll")
shutil.copy2(args.desktop, dest / (name + ".exe"))
