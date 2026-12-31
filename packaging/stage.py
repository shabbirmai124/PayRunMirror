"""Stage an isolated, private desktop runtime. Run from the source root."""

import argparse
import py_compile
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
if sys.implementation.name != "cpython" or sys.version_info[:2] != (3, 12):
    parser.error("Use CPython 3.12 to match the embedded runtime.")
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
# Compile outside the payload so source files and build paths never enter it.
for module in (src / "server.py", src / "payroll.py", src / "analytics.py",
               src / "packaging/service.py"):
    py_compile.compile(
        str(module), cfile=str(app / (module.name + "c")), dfile=module.name,
        doraise=True, invalidation_mode=py_compile.PycInvalidationMode.UNCHECKED_HASH,
    )
for f in ("THIRD_PARTY.txt", "LICENSE", "Rust-dependencies.txt"):
    shutil.copy2(src / f, app / f)
(app / "static").mkdir()
for asset in ("app.js", "app.js.LEGAL.txt", "app.css", "index.html"):
    shutil.copy2(src / "static" / asset, app / "static" / asset)
engine = app / "target/release/payrun-engine.exe"

# Rebuild fixtures from deterministic synthetic inputs. Never ship local CSVs.

subprocess.run([sys.executable, str(src / "payroll.py")], cwd=app, check=True)
engine.parent.mkdir(parents=True)
shutil.copy2(args.engine, engine)
shutil.copy2(src / "desktop/icons/icon.ico", dest / "icon.ico")
shutil.copy2(args.loader, dest / "WebView2Loader.dll")
shutil.copy2(args.desktop, dest / (name + ".exe"))
