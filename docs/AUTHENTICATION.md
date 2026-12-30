# Authentication and access control

PayRunMirror uses a reusable access key per local account. The key itself is the bearer credential. There is no password exchange, session cookie, JWT, refresh endpoint, external identity provider or automatic expiration.

## From launch to a decision

1. **Launch.** In source mode [server.py](../server.py) starts on 127.0.0.1:8787. The [packaged service](../packaging/service.py) chooses an available loopback port and reports it to the [Tauri shell](../desktop/src/main.rs). Closing the shell closes the service pipe. The **Account keys** menu opens the local file in Notepad.
2. **Provisioning.** On first launch, `init()` creates `accounts.json` with an independently generated `secrets.token_urlsafe(32)` value for each of three accounts. The source edition uses PM_HOME or the current user's .payrunmirror directory. The packaged service uses the profile directory and SQLite. Account values are readable plaintext in that file.
3. **Sign-in.** The public dashboard assets load without credentials. The [React app](../web/app.tsx) keeps the typed key in component state. Its `api()` helper sends `Authorization: Bearer <access-key>` to `GET /api`, then repeats that header with each API request. It restricts fetches to the same origin and rejects redirects. The app does not save the key in local storage or a URL.
4. **Verification.** The [API](../server.py) checks the host. For API routes, `PayrollRoute` rejects mismatched browser origins and missing or multiple Authorization fields before FastAPI processes the body. An absent Origin is allowed for local clients. After checking the scheme, `auth()` rereads the file, rejects malformed entries or duplicate names and keys, and uses `secrets.compare_digest` on the credential. Only the matched account ID enters request state.
5. **Authorization.** `current_account()` supplies the identity to the endpoint. `role()` enforces access. The server derives the employee ID from the verified account and records the actor in review history. The Rust engine receives normalized payroll inputs, without the access key.
6. **Sign-out and rotation.** Sign-out reloads the dashboard. Replacing or removing a key rejects it on the next request. A rejected key or unreadable credential configuration clears the open report and sign-in state. Revocation cannot erase an already exported report or instantly clear an idle tab.

## Permissions enforced by the API

| Operation | Reviewer | Manager | Employee |
| --- | --- | --- | --- |
| GET /api | Run summaries | Run summaries | Open run IDs, periods and flags only |
| GET /api/{id} | Full report | Full report | Denied |
| POST /api/import or /api/demo | Allowed | Denied | Denied |
| POST /api/{id} | Accept, reopen or flag a finding | Approve a resolved run | Request a correction for own ID |
| DELETE /api/{id}?version=… | Denied | Allowed, including approved runs | Denied |

Employee access applies to open runs in the local organization. There is no additional roster-membership filter. Manager and reviewer changes check the run revision. Accepted findings are required for approval. Approval locks edits and requests. Deletion removes the stored report and history.

## Troubleshooting and key handling

| Response | Meaning | Action |
| --- | --- | --- |
| 401 | Credential missing, invalid, repeated or revoked | Use one current key for this profile. |
| 403 | Disallowed origin or role | Use the local address and the authorized account. |
| 409 | Stale revision, unresolved findings or locked run | Refresh and inspect the state. |
| 503 | Account settings unavailable or engine failure | Read the message. The account-specific response clears the dashboard. |

For rotation, create a fresh independent key locally with Python's `secrets.token_urlsafe(32)` or an approved secrets manager. Keep the same role and ID when replacing a value. Use unique printable ASCII values of at least 32 characters with no surrounding spaces. Replace the file atomically where possible. Test the new key in a fresh window. If a key was shared, replace it immediately. Never send the key or account file to a support channel.

**Trust boundary.** Anyone who can read the profile can obtain all configured keys. The roles support a local evaluation workflow. Separate users requiring independent approval need separate credential custody and stronger identity controls. Keep the service on loopback and secure the profile, backups, logs and exports. The application does not encrypt these files. Database connection settings are separate from user credentials.

See [API regression tests](../tests/test_auth.py), [workflow tests](../tests/test_payroll.py) and [browser test](../tests/browser.py).
