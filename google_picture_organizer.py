"""API-only organizer for Google Photos app-created content."""
import argparse
import datetime as dt
import json
import os
from pathlib import Path
import sys
import time

from dotenv import load_dotenv
from google.auth.transport.requests import AuthorizedSession, Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow

BASE = "https://photoslibrary.googleapis.com/v1/"
SCOPES = [
    "https://www.googleapis.com/auth/photoslibrary.readonly.appcreateddata",
    "https://www.googleapis.com/auth/photoslibrary.appendonly",
    "https://www.googleapis.com/auth/photoslibrary.edit.appcreateddata",
]
NOTICE = "Only media and albums accessible to this OAuth application are included; not the full Google Photos library."

def years(value):
    parts = value.split("-")
    if len(parts) not in (1, 2) or any(not p.isdigit() or len(p) != 4 for p in parts):
        raise argparse.ArgumentTypeError("Use YYYY or YYYY-YYYY")
    first, last = int(parts[0]), int(parts[-1])
    if not 1 <= first <= last <= 9999:
        raise argparse.ArgumentTypeError("Invalid year range")
    return range(first, last + 1)

def credentials(interactive):
    token = Path(os.getenv("TOKEN_FILE") or os.getenv("GOOGLE_TOKEN_FILE") or "env/google_token.json")
    creds = Credentials.from_authorized_user_file(str(token), SCOPES) if token.exists() else None
    if creds and not creds.valid and creds.refresh_token:
        creds.refresh(Request())
    if not creds or not creds.valid or not creds.has_scopes(SCOPES):
        if not interactive:
            raise RuntimeError("Run --auth first; scheduled runs do not initiate login.")
        client_id = os.getenv("CLIENT_ID") or os.getenv("GOOGLE_CLIENT_ID")
        client_secret = os.getenv("CLIENT_SECRET") or os.getenv("GOOGLE_CLIENT_SECRET")
        if not client_id or not client_secret:
            raise RuntimeError("Set CLIENT_ID and CLIENT_SECRET in env/.env")
        flow = InstalledAppFlow.from_client_config({"installed": {
            "client_id": client_id, "client_secret": client_secret,
            "auth_uri": "https://accounts.google.com/o/oauth2/auth",
            "token_uri": "https://oauth2.googleapis.com/token",
            "redirect_uris": ["http://localhost"]
        }}, SCOPES)
        creds = flow.run_local_server(port=0, open_browser=False, access_type="offline", prompt="consent")
    token.parent.mkdir(parents=True, exist_ok=True)
    fd = os.open(token, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w") as f:
        os.fchmod(f.fileno(), 0o600)
        f.write(creds.to_json())
    return creds

class Photos:
    def __init__(self, session):
        self.session = session

    def request(self, method, path, *, retry=True, **kwargs):
        for attempt in range(5):
            response = self.session.request(method, BASE + path, timeout=60, **kwargs)
            if retry and response.status_code in (429, 500, 502, 503, 504) and attempt < 4:
                delay = response.headers.get("Retry-After", "")
                time.sleep(min(120, int(delay)) if delay.isdigit() else 2 ** attempt)
                continue
            if not response.ok:
                raise RuntimeError(f"Google Photos {method} {path}: HTTP {response.status_code}: {response.text[:500]}")
            return response.json() if response.content else {}

    def pages(self, path, key, body=None):
        token = None
        seen = set()
        while True:
            params = {"pageSize": 100 if key == "mediaItems" else 50}
            if token:
                params["pageToken"] = token
            if body is None:
                result = self.request("GET", path, params=params)
            else:
                result = self.request("POST", path, json={**body, **params})
            yield from result.get(key, [])
            token = result.get("nextPageToken")
            if not token:
                break
            if token in seen:
                raise RuntimeError("Repeated pagination token")
            seen.add(token)

    def albums(self):
        result = {}
        for album in self.pages("albums", "albums"):
            result.setdefault(album["title"], []).append(album["id"])
        return result

    def media(self):
        return self.pages("mediaItems", "mediaItems")

    def members(self, album_id):
        return {item["id"] for item in self.pages("mediaItems:search", "mediaItems", {"albumId": album_id})}

    def create(self, title):
        # Do not blindly retry creation: a lost response could create duplicates.
        return self.request("POST", "albums", retry=False, json={"album": {"title": title}})["id"]

    def add(self, album_id, ids):
        for offset in range(0, len(ids), 50):
            self.request("POST", f"albums/{album_id}:batchAddMediaItems",
                         json={"mediaItemIds": ids[offset:offset + 50]})

def capture_year(item):
    value = item.get("mediaMetadata", {}).get("creationTime", "")
    try:
        return dt.datetime.fromisoformat(value.replace("Z", "+00:00")).year
    except (ValueError, TypeError, AttributeError):
        return None

def organize(api, selected, *, dry=False, create_only=False, scan=False):
    grouped = {}
    unknown = 0
    if not create_only:
        for item in api.media():
            year = capture_year(item)
            if year is None:
                unknown += 1
            elif selected is None or year in selected:
                grouped.setdefault(year, set()).add(item["id"])
    targets = sorted(selected if selected is not None and not scan else grouped)
    print(f"Accessible matching media: {sum(map(len, grouped.values()))}; unknown dates: {unknown}")
    if scan:
        for year in sorted(grouped):
            print(f"{year}: {len(grouped[year])}")
        return
    albums = api.albums()
    for year in targets:
        title = str(year)
        matches = albums.get(title, [])
        if len(matches) > 1:
            raise RuntimeError(f"Multiple accessible albums named {title}; resolve ambiguity first.")
        ids = grouped.get(year, set())
        if matches:
            album_id = matches[0]
            missing = sorted(ids - api.members(album_id)) if ids else []
            print(f"{title}: reuse album; {len(missing)} additions; {len(ids)-len(missing)} already present")
        else:
            print(f"{title}: {'would create' if dry else 'creating'} album; {len(ids)} additions")
            missing = sorted(ids)
            if dry:
                continue
            album_id = api.create(title)
        if missing and not dry:
            api.add(album_id, missing)
            if not set(missing).issubset(api.members(album_id)):
                raise RuntimeError(f"{title}: could not verify all additions; rerun to reconcile")
            print(f"{title}: verified {len(missing)} additions")

def main():
    parser = argparse.ArgumentParser(description=NOTICE)
    parser.add_argument("--env", default="env/.env")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--auth", action="store_true")
    group.add_argument("--scan", action="store_true")
    group.add_argument("--year", type=years)
    group.add_argument("--all", action="store_true")
    group.add_argument("--create-albums", type=years)
    group.add_argument("--current-year", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    load_dotenv(args.env)
    print(NOTICE)
    try:
        creds = credentials(args.auth)
        if args.auth:
            print("OAuth credentials saved.")
            return 0
        selected = args.year or args.create_albums
        if args.current_year:
            year = dt.date.today().year
            selected = range(year, year + 1)
        with AuthorizedSession(creds) as session:
            organize(Photos(session), selected, dry=args.dry_run,
                     create_only=args.create_albums is not None, scan=args.scan)
        return 0
    except Exception as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

if __name__ == "__main__":
    sys.exit(main())
