import pathlib, sys, subprocess, tempfile

root = pathlib.Path(__file__).resolve().parent
stage = pathlib.Path(sys.argv[1]).resolve()
name = stage.name
assert name == "PayRunMirror"
assert (stage / (name + ".exe")).is_file() and (stage / "runtime/python.exe").is_file()
out = pathlib.Path(sys.argv[2]).resolve()
out.mkdir(exist_ok=True, parents=True)
script = (
    (root / "setup.nsi")
    .read_text()
    .replace("@NAME@", name)
    .replace("@OUT@", (out / (name + "-Setup-x64.exe")).as_posix())
    .replace("@STAGE@", stage.as_posix())
)
with tempfile.TemporaryDirectory() as tmp:
    file = pathlib.Path(tmp) / "package.nsi"
    file.write_text(script)
    subprocess.run(["makensis", "-V2", str(file)], check=True)
