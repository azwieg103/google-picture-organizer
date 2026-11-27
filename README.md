# Google Picture Organizer

API-only Python utility for organizing accessible Google Photos media into annual albums. Companion to [google-picture-sync](https://github.com/azwieg103/google-picture-sync).

## Limitations

Google's March 31, 2025 API restrictions limit listing and editing to app-created content. This tool cannot enumerate ordinary phone uploads or albums created by another OAuth application. Use the same OAuth application as the uploader where possible; this does not grant access to phone uploads. No browser automation is used. Initial OAuth consent requires a browser once; subsequent runs use a refresh token. See [Google Photos API updates](https://developers.google.com/photos/support/updates).

## Installation (AlmaLinux 10)

```bash
git clone https://github.com/azwieg103/google-picture-organizer.git
cd google-picture-organizer
python3 -m venv .venv
.venv/bin/pip install .
cp env/.env.example env/.env
chmod 600 env/.env
```

Enable the Photos Library API in Google Cloud and configure a Desktop OAuth client. Set GOOGLE_CLIENT_ID and GOOGLE_CLIENT_SECRET in env/.env. Run authentication from a machine with access to the local OAuth callback; open the printed URL in a browser. Keep the token private. OAuth testing-mode refresh tokens may expire.

```bash
.venv/bin/google-picture-organizer --auth
.venv/bin/google-picture-organizer --scan
.venv/bin/google-picture-organizer --year 2026 --dry-run
.venv/bin/google-picture-organizer --year 2026
.venv/bin/google-picture-organizer --year 2022-2026
.venv/bin/google-picture-organizer --create-albums 2022-2026
.venv/bin/google-picture-organizer --all
.venv/bin/google-picture-organizer --current-year
```

Explicit year ranges create missing albums even if no accessible media is found. All-years mode creates albums for detected capture years. Existing accessible albums are reused; duplicate accessible album titles cause an error. Albums invisible to this OAuth app cannot be detected and may have the same name as newly created albums. Media is grouped using the year of Google's creationTime timestamp (UTC); missing dates are reported. Existing membership is queried before additions and verified afterward. No originals or album memberships are deleted. Dry runs do not write albums or media. Reruns reconcile membership directly through the API rather than using a local SQLite checkpoint.

## Annual batch

Example: organize the current year on December 31 at 23:00 local time (adjust paths):
```cron
0 23 31 12 * cd /path/to/google-picture-organizer && .venv/bin/google-picture-organizer --current-year
```

Avoid concurrent runs. Run a dry run first and verify the account and album names. A successful run only covers API-visible content, not the entire library.

## Testing

```bash
.venv/bin/python -m unittest discover -s tests -v
```

Mock tests and GitHub Actions are provided. Live Google OAuth and album operations require user validation.
