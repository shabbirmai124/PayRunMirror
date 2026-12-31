# Verification notes

The synthetic fixture covers 10,000 employee IDs across February and March 2026, including four payment currencies, prior-period data and a parallel March run. The Python generator uses Decimal and a deterministic error schedule. Rust computes the payable components independently.

| Check | Observed result |
| --- | --- |
| Injected employee and rule pairs | 240 expected, 240 matched, 0 extra, 0 missed |
| Unique employees flagged | 90 |
| Clean parallel file as proposal without history | 0 findings |
| Rust rounding unit test | Passed |
| Python suite | 21 passed on Linux with SQLite. All six workflow tests also passed against disposable PostgreSQL. |
| Web | TypeScript build and Chromium workflow passed |

9 cases per 1,000 employees include omission, duplication, zero overtime, incorrect bonus, deduction, base, leave, arithmetic and a historical salary variation. Several findings can describe a single case. Additional tests exercise malformed data, precision, history-only employees, unsupported comparisons, policy tolerance, net-neutral changes, stale edits, strict review indices, subsecond ordering, role enforcement, deletion and locking.

The browser test signs in, runs the demo, locates E00001, accepts a synthetic variance, exports a CSV, verifies the DuckDB count and imports all four files at a narrow viewport. It also tries selected empty optional files and verifies a clean comparison with both optional inputs left blank. Testing used Linux with Python 3.12. Real provider exports, security certification, sustained multi-user load and statutory compliance have not been tested. The scenario counts provide no estimate of accuracy on unseen production payrolls.

The FastAPI test client may print a Starlette deprecation warning for httpx. The pinned version completed the suite. Review test transport support before upgrading.

The browser test rotates the reviewer key while a report is open, refreshes, verifies the report and key have cleared, then signs in as a manager and signs out. It also submits an employee request, checks that inspecting a finding preserves a manager’s approval draft and refreshes after another manager deletes the selected report. The Python suite checks the checked-in CSV fixtures against expected.csv and rejects repeated or unknown import fields. API tests cover duplicate headers, malformed credentials, origin checks, role enforcement before data access, and upload authorization. The packaged-service smoke test uses a temporary local profile and Linux dependencies. The browser workflow also checks combined filters, the filtered download, clearing filters and the input hashes.

## Windows x64 release 1.1.5

The [Windows runner](https://github.com/shabbirmai124/PayRunMirror/actions/runs/52908507981) installed the compiled application, verified the bundled service and demo, opened and closed the desktop window, and checked removal and account preservation. Extraction matched all 574 staged files. The application folder contains compiled Python modules, bundled frontend assets and no application source files or source maps. The embedded runtime includes third-party dependencies.

The public release uses an independent distribution branch. The anonymous download and its checksum matched the Windows-tested build. For the **Check Windows installer** workflow, use tag `payrunmirror-v1.1.5` and digest `5f4748bcae5367138282208805734e21b0f172360e021c52503ff69b8e983b8d`.

## Windows x64 release 1.1.4

The [Windows runner](https://github.com/shabbirmai124/PayRunMirror/actions/runs/52899795513) checked the installer digest, installed silently, ran the bundled service with an isolated user profile, verified the demo counts and report retrieval, launched and closed the desktop window, then uninstalled and confirmed the account file remained. The extraction audit matched all 574 staged files and checked 37 x64 binaries with 2,944 bundled symbol imports and no missing symbols.

Desktop window detection is a smoke test. The interactive workflow was tested separately in Chromium on Linux. The native file dialogs, browser fallback, upgrades over older installations, signing and compatibility across Windows versions remain unverified. Use the **Check Windows installer** workflow with a published tag and trusted SHA-256 digest to repeat the Windows check.

## Repeat locally

From the project root with the dependencies installed and the Rust engine built, run:

```sh
cargo test --locked
python -m unittest discover -s tests -v
npm ci
npm run build
python -m tests.browser
```

For a PostgreSQL-only workflow check, set PM_TEST_POSTGRES to a dedicated disposable database and run `python -m unittest tests.test_payroll.Workflow -v`. Never point tests at an operational database.
