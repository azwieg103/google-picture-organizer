# Google Picture Organizer

Organize pictures and videos **already in Google Photos** into annual albums by their original capture date. The organizer is a separate companion to [google-picture-sync](https://github.com/azwieg103/google-picture-sync), which handles migration from Google Drive.

> **Status:** Design and planned CLI. The features and commands in this README are specifications, not yet implemented.

## Core workflow: automatically create and populate albums

For each year found in the Google Photos collection, the organizer will:

1. Identify the media item's original capture year (not its upload year, where the date is available).
2. Look for an existing album whose name exactly matches the year (for example, `2026`).
3. **Automatically create that year album if it does not exist.** No manual album setup is required.
4. Add photos and videos from that year to the corresponding album.
5. Skip photos already in the destination album, preserving other album memberships.
6. Save progress locally so subsequent runs only need to handle newly discovered/unorganized media.

The organizer must support **any detected year**, not only 2022–2026. Existing albums are reused, including those previously created by `google-picture-sync`. Missing albums can also be pre-created for an explicitly requested year range, including years with no media, through `--create-albums`.

**Safety:** never delete originals, remove media from other albums, trash anything, or upload duplicates. A `--dry-run` must never create albums or modify media. Validate the browser workflow with a test account/album before an unattended production run.

## Google Photos integration

Google Photos API access is restricted: since March 31, 2025, the Library API does not generally allow a new application to enumerate or manage the entire existing library, including phone uploads. The Picker API requires user selection and is not a substitute for an unattended full-library scan.

Consequently, the **primary planned approach is Playwright browser automation** of the Google Photos website. Authentication uses a persistent local browser session; the Google API OAuth credentials in `env/.env` are optional for supported API operations. OAuth credentials do not bypass Google Photos API restrictions. Web automation is unofficial and selectors and authentication can change, so these operations must be tested before use.

References: [Photos API changes](https://developers.google.com/photos/support/updates), [authorization](https://developers.google.com/photos/overview/authorization), [album API](https://developers.google.com/photos/library/reference/rest/v1/albums).

## Platform and prerequisites

- Python 3.11 or later
- Playwright and a supported Chromium installation
- AlmaLinux / RHEL 10 or a comparable Linux distribution
- An interactive Google Photos login for initial browser authentication
- SQLite for checkpointing, organization history, and resumability

Packaging, installation commands, and dependency manifests will be added as the application is implemented.

## Directory layout (planned)

```text
google-picture-organizer/
├── README.md
├── .gitignore
├── env/
│   ├── .env.example           # Safe template committed to Git
│   └── .env                   # Real configuration; never commit
├── google_picture_organizer/
│   ├── cli.py
│   ├── browser.py
│   ├── albums.py
│   ├── scanner.py
│   └── state.py
├── data/                      # SQLite state, ignored by Git
├── logs/                      # Logs, ignored by Git
└── .browser-session/          # Authenticated browser state, ignored by Git
```

## Configuration

Create `env/.env` from the provided template:

```bash
cp env/.env.example env/.env
chmod 600 env/.env
```

Example configuration:

```dotenv
# Browser workflow (needed to organize media across the existing library)
GOOGLE_PHOTOS_URL=https://photos.google.com/
BROWSER_HEADLESS=false
BROWSER_SESSION_DIR=.browser-session

# Optional Google OAuth credentials for API-supported workflows ONLY
GOOGLE_CLIENT_ID=
GOOGLE_CLIENT_SECRET=
GOOGLE_TOKEN_FILE=env/google_token.json

# Organization
ALBUM_NAMING_MODE=year
AUTO_CREATE_ALBUMS=true
PRESERVE_EXISTING_ALBUMS=true
DRY_RUN=true
SQLITE_PATH=data/organizer.sqlite3
LOG_LEVEL=INFO
```

**Authentication notes:** `--auth` will open an interactive Chromium window for login and store browser session data locally. Never put a Google password into `.env`. Keep `env/.env`, OAuth tokens, browser profile/cookies, logs, and SQLite state outside version control. Use `--headless` for scheduled runs only after interactive login and testing.

## Planned CLI

```bash
# Authenticate once through the browser
google-picture-organizer --auth

# Inventory media and discover capture years
google-picture-organizer --scan

# Preview all changes, including which albums would be created
google-picture-organizer --dry-run --year 2022-2026

# Create missing yearly albums as needed, then organize the media
google-picture-organizer --year 2022-2026

# Explicitly create yearly albums for a range, even if empty
google-picture-organizer --create-albums 2022-2026

# Automatically detect all years; create missing albums and organize
google-picture-organizer --all

# Show last run, album creation, additions, skips, errors, and checkpoints
google-picture-organizer --status
```

The `--year` argument accepts a single year or inclusive range. `--all` automatically handles older or newer years, including years not previously represented by an album. Automatic album creation is enabled by default; a future `--no-create-albums` option should permit organization into existing albums only.

## Reliability and safety requirements

- Idempotent: rerunning must not make duplicate album entries.
- Resume safely after crashes, rate limits, or browser interruptions.
- Keep a record of discovered media, destination album, and verified completion.
- Do not treat an item as processed until its album membership has been verified.
- Use bounded retries and delays to avoid repeated rapid interactions.
- Detect multiple similarly named albums and require an unambiguous selection; do not silently create duplicates.
- Report missing or uncertain capture dates; do not assign a year based on upload time without explicit approval.
- Capture diagnostic logs without exposing account credentials, browser cookies, or OAuth tokens.
- Separate scan/dry-run actions from writes; never modify anything in dry-run mode.

## Scheduled operation (planned)

Once authentication persistence and browser automation have been tested:

```cron
# Example only: run at 02:30 daily (after implementation and testing)
30 2 * * * /path/to/venv/bin/google-picture-organizer --all --headless
```

Headless browser sessions can expire and Google may request reauthentication. The tool should fail clearly and request an interactive `--auth` instead of attempting to bypass challenges.

## Later enhancements

Optional grouping by month, location, or media type, a richer summary report, and more granular incremental scans. Year-based organization and **automatic creation of missing albums** take priority.
