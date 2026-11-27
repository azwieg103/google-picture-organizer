# Google Picture Organizer

A Python command-line batch utility for organizing existing, API-accessible Google Photos pictures and videos into albums named by capture year (for example, `2026`). Missing yearly albums are created automatically. No browser automation, reuploads, or deletions.

Companion to [google-picture-sync](https://github.com/azwieg103/google-picture-sync).

## Google Photos API limitations

Since March 31, 2025, Google restricts the Photos Library API to app-created content for listing and editing. Use the same Google Cloud OAuth application as your uploader where possible. Ordinary phone uploads and albums created outside that application may not be visible. An invisible album cannot be reused and a new album with the same title may be created. The Picker API does not provide unattended whole-library organization.

Production validation on November 27, 2026: the initial scan reported 9,784 accessible media items. Subsequent full runs reported 10,112 accessible items, zero unknown dates, and zero pending additions across 24 detected capture years, including 636 items from 2026. Authentication, scanning, album discovery and membership reconciliation have been validated. These results do not establish full-library coverage or independently prove that this tool created the albums.

Official references:
- [API changes](https://developers.google.com/photos/support/updates)
- [Authorization and scopes](https://developers.google.com/photos/overview/authorization)
- [Get started](https://developers.google.com/photos/overview/get-started)
- [Google Cloud Console](https://console.cloud.google.com/)

## 1. Configure Google Cloud

If you already use google-picture-sync, reuse its existing Google Cloud project and Desktop OAuth client rather than creating a new application unnecessarily.

For a new setup:

1. Sign in to [Google Cloud Console](https://console.cloud.google.com/).
2. Select or create a project.
3. Open APIs & Services > Library, search for **Photos Library API**, and enable it. [API library](https://console.cloud.google.com/apis/library/photoslibrary.googleapis.com).
4. Open [Google Auth Platform](https://console.cloud.google.com/auth/overview). Configure Branding (app name, support email, developer contact email) and Audience. For a personal Google account, select External; Internal is only available to eligible Workspace organizations.
5. If the app is in Testing, add your Google account under Audience > Test users.
6. Under Data Access, configure the scopes requested below where applicable. Review Google's consent and verification requirements before publishing.
7. Open Clients > Create client, select **Desktop app**, name it, and create it.
8. Copy the Client ID and Client secret into the local configuration. A downloaded OAuth client JSON is not required.

### OAuth scopes

| Scope | Purpose |
| --- | --- |
| `https://www.googleapis.com/auth/photoslibrary.readonly.appcreateddata` | List accessible media and albums and verify membership |
| `https://www.googleapis.com/auth/photoslibrary.appendonly` | Create albums and add supported media |
| `https://www.googleapis.com/auth/photoslibrary.edit.appcreateddata` | Edit app-created album membership |

An External app in Testing generally receives refresh tokens that expire after seven days for these scopes. For annual unattended execution, review the Production publishing and verification requirements in Google Auth Platform. Publishing does not expand Photos API permissions or guarantee permanent tokens.

## 2. Install on AlmaLinux / RHEL 10

Python 3.11+ is required. Python 3.12 installation has been demonstrated on AlmaLinux 10.

```bash
sudo dnf install -y git python3 python3-pip
git clone https://github.com/azwieg103/google-picture-organizer.git
cd google-picture-organizer
python3 -m venv .venv
.venv/bin/pip install .
cp env/.env.example env/.env
chmod 600 env/.env
```

For updates:

```bash
git pull --ff-only origin main
.venv/bin/pip install .
```

## 3. Configure env/.env

```dotenv
CLIENT_ID=your_desktop_oauth_client_id
CLIENT_SECRET=your_desktop_oauth_client_secret
TOKEN_FILE=env/google_token.json
```

Existing google-picture-sync configuration using these variable names is compatible. Copy the configuration, not necessarily its token: the organizer requests its own scopes. Keep token paths separate to avoid overwriting another application's credentials. Legacy GOOGLE_CLIENT_ID, GOOGLE_CLIENT_SECRET and GOOGLE_TOKEN_FILE names are also supported. Run from the repository directory so relative paths resolve correctly.

Never commit env/.env or token JSON files. The repository ignores them. Use a private directory and restrictive permissions for any custom token path.

## 4. Authorize Google Photos

```bash
.venv/bin/google-picture-organizer --auth
```

Open the printed authorization URL in a browser on the machine that can reach the local loopback callback. Select the Google account containing your photos and approve the permissions. The program automatically generates the token JSON; no manual JSON download is necessary.

Expected output: `OAuth credentials saved.`

Initial OAuth consent is interactive; scans and batch organization use REST APIs without browser automation. If a token expires or is revoked, reauthorization may be needed. If an existing token prevents reauthorization, securely move it aside and run --auth again.

## 5. Scan and preview

```bash
.venv/bin/google-picture-organizer --scan
.venv/bin/google-picture-organizer --all --dry-run
```

The scan reports accessible media counts by year and unknown dates. Dry run reports existing albums, missing albums, additions and existing membership without creating albums or modifying media. Review the results before applying changes. Token refresh may still update the local token file.

## 6. Organize photos

```bash
# Organize all detected capture years
.venv/bin/google-picture-organizer --all

# Organize a specific year or inclusive range
.venv/bin/google-picture-organizer --year 2026
.venv/bin/google-picture-organizer --year 2022-2026

# Create missing yearly albums only, including empty years
.venv/bin/google-picture-organizer --create-albums 2022-2026

# Automatically select the current local calendar year
.venv/bin/google-picture-organizer --current-year
```

Add --dry-run to preview any organization or album-creation command.

The organizer uses Google's mediaMetadata.creationTime timestamp year (UTC), not the upload date. Missing dates are reported and skipped. It reuses exact-title accessible albums, stops on ambiguous duplicate accessible titles, creates missing albums, adds media in batches of up to 50, and verifies additions. Explicit year ranges can create empty albums. All-years mode only creates albums for discovered years. Reruns reconcile actual album membership directly through the API rather than maintaining a separate database. Never run multiple instances concurrently.

## 7. Weekly batch via cron (recommended)

The deployed schedule runs every Sunday at 11 AM local time. Use an explicit working directory because the configuration and token paths are relative.

```cron
# Weekly Google Pictures Move to Album Sundays 11AM
0 11 * * 7 cd /data/home/andrew/google-picture-organizer && .venv/bin/google-picture-organizer --all
```

Optional logging: append `>> organizer.log 2>&1` to the command. Protect logs from other users. Check the installed schedule with `crontab -l`.

The --all command discovers every API-accessible capture year on each run. For example, when the first accessible 2027 photo or video appears, it will reuse an accessible album named 2027 or automatically create it if absent. No annual cron edits are required. It does not create an empty future-year album unless explicitly requested with --create-albums 2027. Existing membership is reconciled each run; new or late-arriving accessible media from older years is also included.

### Alternative: annual batch

Example: run on December 31 at 23:00 local time. Adjust the absolute path for your installation.

```cron
0 23 31 12 * cd /data/home/andrew/google-picture-organizer && .venv/bin/google-picture-organizer --current-year >> organizer.log 2>&1
```

Alternatively run on January 1 for the completed previous year:

```cron
0 3 1 1 * cd /data/home/andrew/google-picture-organizer && .venv/bin/google-picture-organizer --year "$(date -d yesterday +\%Y)" >> organizer.log 2>&1
```

The escaped percent sign is required in crontab. The January option captures more late-year uploads, but photos uploaded after the run still require another run. Ensure the OAuth refresh token is valid before scheduling. Review logs and nonzero exit codes. Keep logs private.

## CLI reference

| Option | Function |
| --- | --- |
| --auth | Obtain or reuse OAuth credentials |
| --scan | Read-only inventory by year |
| --all | Organize all accessible years |
| --year YYYY or YYYY-YYYY | Organize selected years |
| --create-albums YYYY or YYYY-YYYY | Create missing albums without adding media |
| --current-year | Organize current year |
| --dry-run | Preview album and media changes |
| --env PATH | Override env/.env location |
| --help | Display command help |

## Troubleshooting

- **403 / access denied:** confirm Photos Library API is enabled, account is an allowed test user, and requested scopes were granted.
- **invalid_grant:** token may be expired or revoked; reauthorize using a fresh token file.
- **redirect error:** use a Desktop OAuth client and ensure the browser can reach the loopback callback.
- **429:** API rate limit; bounded retries are built in for reads and membership operations. Album creation is not blindly retried because it could create duplicates.
- **Zero or missing years:** Google may not expose those items to this application. This is not evidence that the pictures are absent from Google Photos.
- **Duplicate album names:** resolve ambiguous visible albums before rerunning. Invisible albums cannot be detected by the API.
- **Slow scan:** the program paginates through accessible media; wait for the final summary. Per-page progress is not currently implemented.

## Testing and safety

```bash
.venv/bin/python -m unittest discover -s tests -v
```

Mock tests and GitHub Actions are included. Live authentication, scanning and repeated full-run membership reconciliation have succeeded. The observed full runs required no writes; independently validate album creation and membership additions when new accessible media appears. The weekly cron entry has been installed by the operator, but a scheduled execution has not yet been observed. The application never deletes photos, removes existing memberships, or uploads duplicate media.
