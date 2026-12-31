# Windows x64 packaging

Run from the repository root. Use a fresh staging directory. This recipe targets a Linux host with a MinGW-w64 compiler and resource compiler, Rust with the x86_64-pc-windows-gnu target, NSIS 3.11, Python 3.12 and Node 22+. Obtain the official CPython 3.12 x64 embeddable distribution, verify it, and extract it directly into build/python. Place the x64 WebView2Loader.dll from the locked webview2-com-sys crate in build/. Review all applicable runtime and library redistribution terms before distribution.

```sh
npm ci
npm run build
python -m pip install --no-compile --target build/packages/Base --platform win_amd64 --python-version 3.12 --only-binary=:all: -r packaging/base.txt
python -m pip install --no-compile --target build/packages/Extra --platform win_amd64 --python-version 3.12 --only-binary=:all: -r packaging/extra.txt
export CARGO_TARGET_X86_64_PC_WINDOWS_GNU_LINKER=x86_64-w64-mingw32-gcc
cargo build --release --locked --target x86_64-pc-windows-gnu
cargo build --release --locked --target x86_64-pc-windows-gnu --manifest-path desktop/Cargo.toml
python packaging/stage.py --out stage --python build/python --packages build/packages --loader build/WebView2Loader.dll --desktop desktop/target/x86_64-pc-windows-gnu/release/payrunmirror.exe --engine target/x86_64-pc-windows-gnu/release/payrun-engine.exe
python packaging/make_installer.py stage/PayRunMirror dist
```

DuckDB uses the Visual C++ runtime. The staging script expects the matching MSVCP140 library in the NumPy wheel. It regenerates synthetic examples from payroll.py. Never place customer records, a database or credentials in the staging folder.

For an isolated service check on Linux, build the host engine with `cargo build --release --locked` and run `python packaging/verify_service.py stage/PayRunMirror`. For Windows, use `python packaging/verify_service.py stage/PayRunMirror --native` on a test machine. The latter uses the staged runtime for the server. Separately validate setup, desktop launch, browser fallback, Account keys, downloads and removal on Windows. Review the release version in setup.nsi before publishing. The source repository includes no signed installer.

## Public builds

Use CPython 3.12 to compile the application modules for the embedded interpreter. The shell launches `app/service.pyc`. Staging copies only the runtime assets from `static/`. Run the payload audit after extracting a fresh installer with 7-Zip.

```sh
7z x -oconfirm/PayRunMirror dist/PayRunMirror-Setup-x64.exe
python -m pip install pefile
python packaging/check_payload.py PayRunMirror
(cd dist && sha256sum PayRunMirror-Setup-x64.exe > SHA256SUMS.txt)
```

Keep the project repository private. Publish the verified installer and checksum from a distribution branch with independent history. Never push the source branch or build workspace to the public remote. The application ships compiled Python bytecode and bundled browser JavaScript. Both can be inspected by recipients. Keep secrets out of distributed code.
