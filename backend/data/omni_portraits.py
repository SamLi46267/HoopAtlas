"""Resolve the archived roster's verified reference IDs to local display thumbnails."""
import hashlib
import json
import re
import sqlite3
import sys
import time
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parents[2]
PUBLIC = ROOT / "frontend/public"
INDEX = "https://raw.githubusercontent.com/alexnoob/BasketBall-GM-Rosters/master/player-photos.json"
HOSTS = {"i.imgur.com", "www.thedraftreview.com", "www.basketball-reference.com", "i.ibb.co",
         "www.latimes.com", "www.cavshistory.com", "upload.wikimedia.org", "i.pinimg.com",
         "www.legendsofbasketball.com", "cdn.nba.com", "images.findagrave.com", "media.mlive.com",
         "2.bp.blogspot.com", "3.bp.blogspot.com", "1.bp.blogspot.com"}


PLACEHOLDER = "b3ebe78bfd1cecb8880e51e6a48c9093c5cfb7065f981826d12fb4c01a1b0965"


def cache(archive_only=False):
    conn = sqlite3.connect(ROOT / "backend/data/omnicourt.sqlite")
    catalog = json.loads((ROOT / "frontend/src/components/nbaHeadshots.json").read_text(encoding="utf8"))
    people = conn.execute("SELECT player_id, photo_id, nba_id FROM identities WHERE photo_id IS NOT NULL").fetchall()
    seen = {bytes.fromhex(PLACEHOLDER)}
    blocked = set()
    cached = []
    last = {}
    with httpx.Client(timeout=8) as client:
        photos = client.get(INDEX).raise_for_status().json()
        priorities = dict(conn.execute("SELECT player_id,career_minutes FROM players"))
        people.sort(key=lambda person: ("basketball-reference.com" not in photos.get(person[1], ""),
                                       -priorities[person[0]]))
        for pid, ref, nba_id in people:
            if not re.fullmatch("dbb-[a-z0-9]+", pid) or not re.fullmatch("[a-z0-9]+", ref):
                raise ValueError("Invalid portrait ID")
            path = PUBLIC / "player-portraits" / pid
            options = [photos.get(ref, ""), catalog["historicalPhotoBase"] + ref + ".jpg",
                       f"https://cdn.nba.com/headshots/nba/latest/260x190/{nba_id}.png"]
            found = next((file for file in (path.with_suffix(".jpg"), path.with_suffix(".png")) if file.exists()), None)
            if found:
                seen.add(hashlib.sha256(found.read_bytes()).digest())
            sources = options
            if archive_only:
                sources = [options[1]]
            for url in dict.fromkeys(sources):
                if found:
                    break
                address = httpx.URL(url)
                host = address.host
                if address.scheme != "https" or host not in HOSTS or host in blocked or address.port:
                    continue
                interval = 3.2 if host == "www.basketball-reference.com" else 0.45
                time.sleep(max(0, last.get(host, 0) + interval - time.monotonic()))
                last[host] = time.monotonic()
                try:
                    response = client.get(address)
                except httpx.HTTPError:
                    continue
                if response.status_code in (403, 429):
                    blocked.add(host)
                    print(host, response.status_code, "further requests suspended", flush=True)
                data = response.content
                if response.status_code != 200 or not 1800 <= len(data) <= 240000:
                    continue
                extension = ".jpg" if data.startswith(bytes.fromhex("ffd8ff")) else ".png" if data.startswith(bytes.fromhex("89504e47")) else None
                digest = hashlib.sha256(data).digest()
                if not extension or digest in seen:
                    continue
                seen.add(digest)
                found = path.with_suffix(extension)
                found.write_bytes(data)
            fallback = httpx.URL(options[0])
            indexed = fallback.scheme == "https" and fallback.host in HOSTS and not fallback.port
            source = options[0] if indexed and fallback.host != "www.basketball-reference.com" else options[1]
            if found:
                source = "/" + found.relative_to(PUBLIC).as_posix()
            cached.append((source, pid))
            if len(cached) % 25 == 0 or len(cached) == len(people):
                with conn:
                    conn.executemany("UPDATE players SET headshot_url=? WHERE player_id=?", cached[-25:])
                print(len(cached), "checked,", len(seen) - 1, "local portraits", flush=True)
    conn.close()


if __name__ == "__main__":
    cache("--archive" in sys.argv[1:])
