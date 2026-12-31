# PayRunMirror

**Verify a payroll run before authorizing payment.** PayRunMirror compares an approved roster with a proposed payroll, shows the difference for each employee and records who reviewed it. It runs locally for one organization. Payment authorization and changes to payroll stay in your payroll system.

**[Download PayRunMirror 1.1.5 for Windows x64](https://github.com/shabbirmai124/RetrofitDelta-PayRunMirror/releases/download/payrunmirror-v1.1.5/PayRunMirror-Setup-x64.exe)** · No GitHub login required · 31.8 MiB · [SHA-256 checksum](https://github.com/shabbirmai124/RetrofitDelta-PayRunMirror/releases/download/payrunmirror-v1.1.5/SHA256SUMS.txt) · [Release notes](https://github.com/shabbirmai124/RetrofitDelta-PayRunMirror/releases/tag/payrunmirror-v1.1.5)

[Install on Windows](#windows-installation) · [Run from source](#quick-start) · [Try the demo](#guided-demo) · [Check CSV formats](#csv-reference) · [Troubleshoot](#troubleshooting)

![PayRunMirror dashboard showing the March 2026 demo roster, flagged employees and individual findings](docs/images/dashboard.png)

The March 2026 demo finds **240 discrepancies across 90 of 10,000 employees**. The dashboard counts people and findings separately because a single payroll error can trigger several checks.

| What you want to do | Where to start |
| --- | --- |
| Review a payroll run | [Investigate a missing payment](#investigate-a-missing-payment) · [Filter outstanding findings](#focus-on-outstanding-findings) |
| Understand a difference | [Trace an overtime error](#trace-one-error-across-four-checks) · [Check calculation rules](#calculation-rules) |
| Resolve a request and sign off | [Employee and manager walkthrough](#submit-and-resolve-an-employee-request) · [Verify the decision](#verify-the-decision) |
| Keep a record of the review | [Report exports and analysis](#exports-and-analysis) · [Security and storage](#security-and-storage) |
| Evaluate or extend the software | [Architecture](#architecture) · [Development](#development) · [Test coverage](TESTING.md) |

> [!IMPORTANT]
> This is a local pilot. Start with the supplied synthetic files. The default profile contains keys for all three roles. Have your security and payroll teams review access, storage and retention before using real payroll data.

## Windows installation

The installer includes the app, Python runtime, Rust engine and synthetic examples. It installs for the current Windows user. Anyone can download the installer and checksum without a GitHub account. The public download is hosted separately from the private development repository.

### Verify the download

The installer is **unsigned**. Download both release files into the same folder. Open PowerShell there and run the following check before opening the installer. If the check fails, stop and download both files again from the [v1.1.5 release](https://github.com/shabbirmai124/RetrofitDelta-PayRunMirror/releases/tag/payrunmirror-v1.1.5).

```powershell
$expected = ((Get-Content .\SHA256SUMS.txt -TotalCount 1) -split '\s+')[0]
$actual = (Get-FileHash .\PayRunMirror-Setup-x64.exe -Algorithm SHA256).Hash
if ($actual -ne $expected) { throw "Installer checksum mismatch" }
"Checksum verified"
```

The checksum checks the file against the release copy. It cannot verify the publisher's identity.

### Install and launch

1. Close any running copy of PayRunMirror. Run `PayRunMirror-Setup-x64.exe` and start **PayRunMirror** from the Start menu.
2. The desktop window uses Microsoft Edge WebView2. If needed, choose **PayRunMirror in browser** and keep the launcher dialog open while working.
3. Open **Account keys** in the desktop menu or open `%USERPROFILE%\.payrunmirror\accounts.json` locally. Copy only the value for `reviewer:analyst` and sign in. Continue with the [guided demo](#guided-demo).

The [Windows installation test](https://github.com/shabbirmai124/PayRunMirror/actions/runs/52908507981) verified the installer digest, ran the bundled demo, opened and closed the desktop window, and confirmed that removal preserved the account file. The [public download test](https://github.com/shabbirmai124/RetrofitDelta-PayRunMirror/actions/runs/52908622113) checks both files without GitHub credentials. See [verification notes](TESTING.md) for the limits of this test.

The app lives in `%LOCALAPPDATA%\Programs\PayRunMirror`. For startup issues, check `%LOCALAPPDATA%\PayRunMirror\startup.log`. Uninstall through Windows **Installed apps**. The account file and database remain in your profile.

## Quick start

Use these steps to run from source. Windows installer users can skip to [the role guide](#3-sign-in).

### 1. Install the prerequisites

Use [Python 3.12](https://www.python.org/downloads/) and [stable Rust with Cargo](https://rustup.rs/). Rust needs a native linker. On Windows, install the MSVC C++ build tools and Windows SDK. On macOS, install Xcode Command Line Tools. On Debian or Ubuntu, install `build-essential` and ensure Python has `venv` support.

The first launch downloads dependencies, creates `.venv` and builds the Rust engine. The compiled React interface ships in [static/](static/). The default SQLite setup can run offline after installation.

### 2. Start the local service

Clone the repository or extract the GitHub ZIP into a writable folder. If you use the ZIP, open a terminal in the extracted folder and skip the clone commands.

```sh
git clone https://github.com/shabbirmai124/PayRunMirror.git
cd PayRunMirror
```

| Platform | Launch command | Default account file |
| --- | --- | --- |
| Windows | `py -3.12 start.py` or double-click [Start-Windows.cmd](Start-Windows.cmd) | `%USERPROFILE%\.payrunmirror\accounts.json` |
| macOS or Linux | `python3 start.py` | `~/.payrunmirror/accounts.json` |

### 3. Sign in

Open **[http://127.0.0.1:8787](http://127.0.0.1:8787)**. Keep the terminal open. It prints the active account file path. Open that file locally and paste only the value beside `reviewer:analyst` into **Access key**, without the quotation marks. Choose **Sign in**.

<p align="center">
  <img src="docs/images/login.png" width="400" alt="PayRunMirror sign-in form with an empty access key field">
</p>

Use **Sign out** to switch accounts. Stop the source server with **Ctrl+C** when finished.

| Demo account | What you can do |
| --- | --- |
| `reviewer:analyst` | Import files, investigate findings, record decisions and export reports. |
| `manager:lead` | Inspect the report and history, export evidence, approve resolved runs and delete runs. |
| `employee:E00001` | List open runs and submit a correction request for E00001. Reports and other submissions remain private. |

## Guided demo

### Investigate a missing payment

1. As the reviewer, choose **Run 10,000-employee demo**. If you already have runs, choose **New run** and then **Run demo**.
2. Search for `E00001` and open **Missing payment**. The approved inputs give an expected payment of USD 1,833.91. The proposed file has no row for this ID. Zero represents the missing amount in this check.
3. Enter the evidence in **Decision and evidence**. Choose **Correction needed** for the missing payment. Correct the data in the source system and import a fresh run. The original report retains its values.

<p align="center">
  <img src="docs/images/finding.png" width="560" alt="Reviewer documenting why the missing payment for E00001 needs correction">
</p>

Use **Accept variance** when evidence supports a difference. **Reopen** returns a finding to Open. Both Open and Correction needed block approval. Notes require 3–500 characters. Avoid bank details and sensitive identifiers.

### Focus on outstanding findings

Select **Pending**, **Net pay** and **JPY** to see the ten unresolved yen net pay differences in the demo. Pending includes both Open and Correction needed. Combine these controls with ID search to narrow the list further.

![Pending net pay findings filtered to JPY with the filtered CSV option](docs/images/filters.png)

**Filtered CSV** includes every matching row, including rows beyond **Show more**. **CSV** always exports the complete run. **Clear filters** resets the list. The four summary figures always describe the full run.

### Trace one error across four checks

Clear the filters and search for `E00003`. The proposed file shows zero overtime. The approved calculation and the parallel export both show **JPY 3,996**.

![Four findings for E00003 with the same negative JPY 3,996 difference](docs/images/overtime.png)

| Check | Expected (JPY) | Proposed (JPY) | Difference (JPY) |
| --- | ---: | ---: | ---: |
| Overtime | 3,996 | 0 | −3,996 |
| Net pay | 280,045 | 276,049 | −3,996 |
| Parallel overtime | 3,996 | 0 | −3,996 |
| Parallel net | 280,045 | 276,049 | −3,996 |

The missing overtime also reduces net pay. The parallel checks independently confirm both differences. **The employee's net shortfall is JPY 3,996.** Adding all four differences would count the same omission four times.

### Compare your own files

Choose **New run**, set **Period** to March 2026 and select the example files below. Keep the default policy. Choose **Verify files**.

![Compare payroll files form with four sample files, the March period and the default comparison settings](docs/images/import.png)

| Exercise | Approved | Proposed | Previous | Parallel | Expected result |
| --- | --- | --- | --- | --- | --- |
| Reproduce the demo | [approved.csv](examples/approved.csv) | [proposed.csv](examples/proposed.csv) | [previous.csv](examples/previous.csv) | [parallel.csv](examples/parallel.csv) | 240 findings |
| Create a clean run | [approved.csv](examples/approved.csv) | [parallel.csv](examples/parallel.csv) | Leave empty | Leave empty | 0 findings |

For the clean run, use the parallel export **in the proposed slot**. Record the eight-character run ID shown beside the period so you can find the same run after switching accounts.

![Clean report with 10,000 employees and zero discrepancies](docs/images/clean.png)

### Submit and resolve an employee request

1. Sign in as `employee:E00001`. Choose **Refresh open runs**, select the clean run by ID and ask the reviewer to check the 15 minutes of March overtime. Choose **Send request**. A new finding blocks approval.
2. Sign in as the reviewer. Select that run and search for **Employee request**. Compare the sample data with the [worked calculation](#calculation-rules). Record why USD 8.91 is correct and choose **Accept variance**.
3. Sign in as the manager. Confirm the run ID, inspect **History** and expand **Input hashes (SHA-256)**. When all findings are accepted, enter an approval note and choose **Approve verification**.

![Employee correction form with an example overtime request and open run selector](docs/images/employee.png)

### When approval becomes available

| Request awaiting review | Ready for approval |
| --- | --- |
| ![Manager controls with an unresolved finding and a disabled approval button](docs/images/blocked.png) | ![Manager controls with a completed approval note and an enabled approval button](docs/images/approval.png) |
| An open request or correction keeps approval disabled. | All findings are accepted and the manager has entered a note. |

Refresh before signing off. Check the run ID again, especially when several reports cover the same month. Filters affect the view only. An unresolved finding outside the current filter still blocks approval.

### Verify the decision

Use **History → Input hashes (SHA-256)** to check exactly which files were submitted. Compare the displayed value with `Get-FileHash .\approved.csv -Algorithm SHA256` in PowerShell. Even a line-ending change alters the hash. A matching hash identifies the file but cannot establish that its payroll data is correct.

![Four input file hashes for the synthetic March verification](docs/images/hashes.png)

Approval locks the report against edits and employee requests. The employee list excludes the approved run on refresh. **History** shows the newest event first, with its actor, time and supporting note.

![Manager view showing the approved run, the reviewer decision and the employee request in reverse chronological order](docs/images/history.png)

> [!WARNING]
> Managers can permanently delete a run and its history, including an approved run. Export required evidence before using **Delete run**. Deletion leaves existing exports and backups in place.

## CSV reference

Use UTF-8 CSV with comma separators and one header row. Each file must contain at least one data row and at most **50,000 data rows** and **12,000,000 bytes**. Column order can vary. Use the exact column names shown below. The files require no names, bank accounts or tax IDs.

**Approved roster** · One row per employee. Enter `base`, `bonus`, `deduction` and `hourly` in the contract currency (`source`). The `currency` column identifies the payment currency. Enter overtime in `minutes` and the final leave balance in `leave`, also in minutes.

```csv
employee,period,source,currency,fx,base,bonus,deduction,minutes,hourly,leave
E00001,2026-03,USD,USD,1,2000,0,175,15,23.75,4800
```

**Proposed payroll** · Enter all amounts in payment currency. The `ot` column holds overtime pay. The example below comes from the clean parallel export.

```csv
employee,period,currency,base,bonus,ot,deduction,net,leave
E00001,2026-03,USD,2000.00,0.00,8.91,175.00,1833.91,4800
```

| Optional input | Period | What the engine checks |
| --- | --- | --- |
| Previous | Immediately preceding calendar month | Base pay variation, currency changes and employees missing from the current roster. New employees skip the variation check. |
| Parallel | Selected month | Exact agreement with a second system on base, bonus, overtime, deduction, net and leave. Missing or unmatched records can also produce findings. |

Both optional inputs use the proposed schema. [expected.csv](examples/expected.csv) is the demo answer key. Keep it out of the import form.

### Validation checklist

- **Employee IDs** are case sensitive. Use 1–48 ASCII letters, digits, dots, underscores or hyphens. Begin with a letter or digit. Preserve leading zeros. Duplicate proposed rows produce a finding. Duplicate IDs in reference files invalidate the import.
- **Periods** use `YYYY-MM`. For January 2026, supply December 2025 as the previous period.
- **Numbers** are unsigned, with at most 11 integer digits. Use a decimal point and omit grouping separators, exponents and currency symbols. Enter zero for a zero amount. Blank values fail validation. Minutes must be whole numbers, with overtime capped at 44,640.
- **FX** is payment currency units per source currency unit. Use a positive rate up to 100,000 with at most six fractional digits. Use 1 when currencies match. The approved file supplies the rate.

| Maximum decimal places | Currency codes |
| --- | --- |
| 0 | JPY |
| 2 | USD, EUR, GBP, BDT, INR, CAD, AUD, CHF, SGD, AED, PKR, BRL, ZAR, CNY |
| 3 | KWD |

## Calculation rules

The Rust engine uses signed 128-bit integers and fixed scales. It rounds each converted component half up to the payment currency precision. Overtime is rounded once after applying the hourly rate, time, multiplier and FX rate.

**Worked example for E00001** from the two CSV rows above, with FX equal to 1 and the default overtime rate.

| Calculation | Result |
| --- | --- |
| Overtime | 23.75 × (15 ÷ 60) × 1.50 = 8.90625 → **USD 8.91** |
| Expected net | 2,000.00 + 0.00 + 8.91 − 175.00 = **USD 1,833.91** |
| Clean export difference | 1,833.91 − 1,833.91 = **USD 0.00** |
| Missing payment difference in the demo | 0.00 − 1,833.91 = **−USD 1,833.91** |

The **Arithmetic** check recomputes net from the proposal's own components. **Net pay** compares the proposal against the approved calculation. A proposal can balance internally and still disagree with the roster.

| Policy | Default | Allowed whole numbers |
| --- | --- | --- |
| Overtime multiplier | 150% | 100–500 |
| Salary change threshold | 10% | 0–1000 |
| Money tolerance | 0 minor units | 0–100 |

For example, a tolerance of 1 allows a difference of USD 0.01, JPY 1 or KWD 0.001. Parallel checks still flag any difference.

A money difference triggers a finding only when its absolute value exceeds the tolerance. Salary variation uses the same strict threshold principle against prior base pay. Any increase from zero triggers a variation finding. The engine skips ambiguous amount comparisons for missing, duplicate or currency-incompatible rows. Match checks use 1 for a match and 0 for a mismatch.

## Exports and analysis

- **Full report** downloads JSON with the policy, SHA-256 hashes of input files, findings, requests, decisions and review history. Compare a retained file's hash with the corresponding report hash to check whether the bytes match.
- **CSV** downloads all findings, even when the table is filtered. It includes amounts, units, statuses and reviewer IDs. Import employee IDs as text in spreadsheet software.
- **DuckDB** groups CSV findings by currency, rule and unit. Run the command below from the project directory with the downloaded CSV path.

```sh
.venv/bin/python analytics.py path/to/export.csv
```

On Windows use `.venv\Scripts\python.exe analytics.py path\to\export.csv`. The signed delta is actual minus expected for money rows. **Never sum across rules to estimate financial exposure.** One payroll error can trigger several checks.

## Architecture

```mermaid
flowchart LR
    UI["React in browser or Tauri"] -->|Local HTTP| API["FastAPI"]
    API -->|Check role| Keys["accounts.json"]
    API -->|Validated JSON| Engine["Rust payroll engine"]
    Engine -->|Findings| API
    API -->|Reports and history| Store["SQLite or PostgreSQL"]
    UI -->|Download| Files["JSON and CSV"]
    Files -->|CSV| Analytics["DuckDB"]
```

The [API](server.py) authenticates each request. [Python](payroll.py) validates CSV data and sends normalized JSON to the [Rust engine](src/main.rs) through standard input. The application stores reports and history. Multipart handling can use temporary files during upload. Retain source CSVs separately if you need to reproduce a run.

For integrations, send `Authorization: Bearer <access-key>` with every API request. Use `POST /api/import` with multipart fields `approved`, `proposed`, `period` and optionally `previous`, `parallel`, `multiplier`, `variation`, `tolerance`. Omit unused files. Unknown and repeated fields are rejected. See [authentication and endpoint permissions](docs/AUTHENTICATION.md) for the complete role matrix.

## Security and storage

Set these environment variables before starting the source server.

| Variable | Default | Purpose |
| --- | --- | --- |
| `PM_HOME` | `~/.payrunmirror` | Private profile containing `accounts.json` and the default SQLite database `runs.db`. |
| `PM_POSTGRES` | Unset | PostgreSQL connection URI for a dedicated database with table creation privileges. Switching stores does not migrate reports. |
| `PM_TEST_POSTGRES` | Unset | Disposable database for workflow tests only. Never use an operational database. |

Use one organization per deployment. Keep credentials outside the repository. Bind the service to loopback and protect the profile, temporary storage, exports and backups with OS permissions and encryption.

### Account administration

Use account names of the form `reviewer:ID`, `manager:ID` or `employee:ID`. Generate a fresh key locally for each account with `python3 -c "import secrets; print(secrets.token_urlsafe(32))"`. On Windows substitute `py -3.12` for `python3`.

Each key must contain at least 32 printable ASCII characters without leading or trailing spaces. Duplicate account names or values invalidate the configuration. Replace or remove a key to revoke it on the next request. An idle tab can retain previously loaded information. Employee accounts can list all open runs for the organization, even when their ID is absent from a roster.

### Deployment limits

Local administrators can read keys and records. The app does not encrypt storage or protect history from a database administrator. Retention is manual. The pilot has no enterprise SSO, live provider integration, automatic tax or labor-law interpretation, or independent validation of roster accuracy and FX rates. Normalize negative adjustments, multiple contracts, split payments and multiple overtime tiers upstream.

### Before a paid deployment

Run a pilot on a dedicated test machine. Have the payroll owner reconcile the findings against independently prepared examples, including each supported currency and overtime policy. Document who can read the account file, approve exceptions, retain reports and restore backups. Test recovery before introducing live data.

For redistribution, review the [license](LICENSE), bundled runtime terms and third-party notices, then establish a signed installer and a supported update process. The local demo profile places all roles under one user's control. Separate user identities and enforce access boundaries before relying on independent approvals.

## Troubleshooting

| Symptom | What to check |
| --- | --- |
| Invalid access key | Use the key value from the active profile. After key rotation, sign in again with the replacement value. |
| Verification unavailable | From the repository root run `cargo build --locked --release` and check that the linker is installed. |
| Import rejected | Check the named file and row. Match the example headers, currency precision and selected month. Previous must use the preceding month, including December for a January run. |
| Run changed | Copy any unsaved note, close the finding and refresh. Confirm the run ID again before acting. If another manager deleted the run, refresh selects the newest remaining report or shows an empty workspace. |
| No open runs | Employees can use **Refresh open runs** after a reviewer creates a run. Switching runs clears the draft. Approved reports are excluded. |

## Development

Run the following commands from the repository root. Use `py -3.12` in place of `python3` on Windows.

```sh
python3 start.py --test
```

The launcher installs dependencies, builds the release engine and runs Rust and Python tests. For frontend changes, install Node.js 22 or later and rebuild the assets served by FastAPI.

```sh
npm ci
npm run build
```

For the optional browser workflow, stop the local service first. Activate the virtual environment with `source .venv/bin/activate` in Bash or `.\.venv\Scripts\Activate.ps1` in PowerShell.

```sh
python -m pip install playwright
python -m playwright install chromium
python -m tests.browser
```

Set `CHROME` to use an existing Chromium executable. The browser test creates a temporary profile and uses synthetic data.

### Additional tools

- Regenerate examples with `python payroll.py`. This replaces the example data. The demo uses Python Decimal independently of the Rust engine.
- For the optional Tauri 2 shell install platform prerequisites (WebView2 and MSVC on Windows, Xcode tools on macOS, GTK3 and WebKitGTK 4.1 development libraries on Linux). Start the backend first, then in a second terminal run `cargo run --locked --release --manifest-path desktop/Cargo.toml`. In development mode the client connects to the running source server. Use the browser for downloads if your system webview does not accept blob downloads.

See [verification notes](TESTING.md) for test commands and coverage, [Windows packaging](packaging/BUILD.md) for installer builds and [third-party notices](THIRD_PARTY.txt) for bundled dependencies.

## License and provenance

PayRunMirror is distributed under the [Apache License 2.0](LICENSE).

This standalone source tree is based on the [payroll component of the combined project](https://github.com/shabbirmai124/RetrofitDelta-PayRunMirror/tree/06b073895a580d6e62eccd98cc7a87075e210a07c3bd61f5f230adf561727ddd/Source/PayRunMirror). It includes changes to authorization, the sign-in interface, tests and packaging. Earlier Windows installers do not include these changes.
