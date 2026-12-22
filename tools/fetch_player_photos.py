"""خط تولید چندمنبعی دانلود آفلاین عکس بازیکنان → `brand/player_photos/{id}.png` (فقط stdlib — بدون requests).

مطابق قانون دائمی ۱۰ (استراتژی چندمنبعی اجباری و صرفاً Association Football / Soccer):
  1. FPL / Premier League official cutouts (`resources.premierleague.com/.../p{code}.png` + مسیر `premierleague25` + تطبیق نام+باشگاه)
  2. ESPN Athlete CDN (`headshot.href` مستقیم + `/headshots/soccer/players/full/{espn_id}.png` + ESPN Soccer Search API)
  3. FotMob CDN (`api/search/suggest` → `images.fotmob.com/image_resources/playerimages/{id}.png`)
  4. Wikipedia Section-0 Infobox (`| image =`) + `pageimages` زبان محلی لیگ (`en` + `es`/`it`/`de`/`fr`) + Wikidata (`P18`)
  5. TheSportsDB v3 (`searchplayers.php` — `strCutout`/`strThumb` با فیلتر اکید `strSport == "Soccer"` + fallback بدون اعراب)

کشف اسکواد ۷ لیگ در مرحله ۲ (با `BROWSER_UA` برای Understat/ESPN و `WIKI_UA` برای ویکی‌مدیا):
  - `eng.1`: FPL `bootstrap-static`
  - `esp.1`, `ita.1`, `ger.1`, `fra.1`: Understat `/getLeagueData/{slug}/{yr}` (+ HTML) ← پشتیبان Football-Data.org `/v4/competitions/{code}/teams` ← پشتیبان ESPN Match Rosters
  - `uefa.champions`, `uefa.europa`: ESPN `scoreboard` + `summary?event={id}` ← پشتیبان Football-Data.org `CL`

دو مرحلهٔ اجرایی روی ویندوز:
  مرحله ۱ (بازیکنان مهم تمام ۷ لیگ — ۲۷۱ بازیکن در `glossary_fa.json`):
    python tools/fetch_player_photos.py --stage 1 --workers 4
  مرحله ۲ (گسترش به تمام بازیکنان فعال تمام ۷ لیگ):
    python tools/fetch_player_photos.py --stage 2 --leagues esp.1,ita.1,ger.1,fra.1,uefa.champions,uefa.europa --workers 8
"""
from __future__ import annotations

import argparse
import codecs
import hashlib
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timedelta, timezone
import json
import os
import re
import sys
import unicodedata
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
GLOSSARY_PATH = ROOT / "config" / "glossary_fa.json"
REGISTRY_PATH = ROOT / "config" / "player_photos.json"
OUT_DIR = ROOT / "brand" / "player_photos"

WIKI_UA = "XGPediaPlayerPhotoFetcher/1.5 (https://t.me/XGPedia; football-data-media) Python-urllib/3"
BROWSER_UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
)
UA = WIKI_UA  # سازگاری با ارجاعات قبلی
TIMEOUT = 15
MIN_PHOTO_BYTES = 1200

# Exact TheSportsDB image URL -> approved content SHA-256.
# Add an entry only after image-specific licence/permission evidence
# has been reviewed and recorded. No pilot image is currently approved.
THESPORTSDB_APPROVED_IMAGE_SHA256_BY_URL: dict[str, str] = {}

ESPN_SOCCER_LEAGUES = ("eng.1", "esp.1", "ita.1", "ger.1", "fra.1", "uefa.champions", "uefa.europa")
UNDERSTAT_LEAGUE_SLUGS: dict[str, str] = {
    "eng.1": "EPL",
    "esp.1": "La_liga",
    "ita.1": "Serie_A",
    "ger.1": "Bundesliga",
    "fra.1": "Ligue_1",
}
FOOTBALL_DATA_CODES: dict[str, str] = {
    "eng.1": "PL",
    "esp.1": "PD",
    "ita.1": "SA",
    "ger.1": "BL1",
    "fra.1": "FL1",
    "uefa.champions": "CL",
}
LEAGUE_NATIVE_WIKI: dict[str, tuple[str, str]] = {
    "esp.1": ("es", "futbolista"),
    "ita.1": ("it", "calciatore"),
    "ger.1": ("de", "Fußballspieler"),
    "fra.1": ("fr", "footballeur"),
}
WIKI_LANG_QUERIES: tuple[tuple[str, str], ...] = (
    ("en", "footballer"),
    ("de", "Fußballspieler"),
    ("fr", "footballeur"),
    ("nl", "voetballer"),
    ("pt", "futebolista"),
    ("es", "futbolista"),
    ("it", "calciatore"),
)


def _slugify(name: str) -> str:
    s = unicodedata.normalize("NFKD", str(name or "")).encode("ascii", "ignore").decode("ascii").lower()
    s = re.sub(r"[^a-z0-9]+", "-", s).strip("-")
    return s or "player"


def _norm_name(name: str) -> str:
    s = unicodedata.normalize("NFKD", str(name or "")).encode("ascii", "ignore").decode("ascii").lower()
    return " ".join(re.sub(r"[^a-z0-9\s]", " ", s).split())


def _title_matches_player(title: str, name_en: str) -> bool:
    """
    Conservative identity match using normalized whole-name tokens.

    Multi-token names require the first name and at least one of the
    final two name tokens to match exactly. Single-token names require
    an exact token match.
    """
    title_tokens = _norm_name(title).split()
    name_tokens = _norm_name(name_en).split()

    if not title_tokens or not name_tokens:
        return False

    title_set = set(title_tokens)
    name_set = set(name_tokens)

    if len(name_tokens) == 1:
        return name_tokens[0] in title_set

    shared = title_set.intersection(name_set)
    final_tokens = set(name_tokens[-2:])

    return (
        name_tokens[0] in title_set
        and bool(final_tokens.intersection(title_set))
        and len(shared) >= 2
    )




def _select_ua(url: str) -> str:
    low = url.lower()
    if any(h in low for h in ("wikipedia.org", "wikimedia.org", "wikidata.org")):
        return WIKI_UA
    return BROWSER_UA


def _read_env_key(name: str) -> str:
    val = str(os.environ.get(name) or "").strip()
    if val:
        return val
    env_path = ROOT / ".env"
    if env_path.exists():
        try:
            for line in env_path.read_text(encoding="utf-8", errors="ignore").splitlines():
                s = line.strip()
                if not s or s.startswith("#") or "=" not in s:
                    continue
                k, v = s.split("=", 1)
                if k.strip() == name:
                    return v.strip().strip('"').strip("'")
        except Exception:
            pass
    return ""


def _http_get_bytes(
    url: str,
    *,
    timeout: int = TIMEOUT,
    accept: str = "*/*",
    extra_headers: dict[str, str] | None = None,
) -> tuple[int, bytes, str]:
    headers = {"User-Agent": _select_ua(url), "Accept": accept}
    if extra_headers:
        headers.update(extra_headers)
    req = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            ctype = str(resp.headers.get("Content-Type") or "")
            return int(resp.status), resp.read(), ctype
    except urllib.error.HTTPError as e:
        return int(e.code), b"", ""
    except Exception:
        return 0, b"", ""


def _http_get_json(
    url: str,
    *,
    timeout: int = TIMEOUT,
    extra_headers: dict[str, str] | None = None,
) -> Any:
    code, raw, _ = _http_get_bytes(url, timeout=timeout, accept="application/json", extra_headers=extra_headers)
    if code != 200 or not raw:
        return None
    try:
        return json.loads(raw.decode("utf-8", errors="replace"))
    except Exception:
        return None


def _is_valid_image(data: bytes, ctype: str = "") -> str | None:
    if len(data) < MIN_PHOTO_BYTES:
        return None
    if data[:8] == b"\x89PNG\r\n\x1a\n":
        return ".png"
    if data[:3] == b"\xff\xd8\xff":
        return ".jpg"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return ".webp"
    if "png" in ctype.lower():
        return ".png"
    if "jpeg" in ctype.lower() or "jpg" in ctype.lower():
        return ".jpg"
    return None


def parse_wikipedia_infobox_image(wikitext: str) -> str | None:
    """استخراج نام فایل تصویر از Section-0 Infobox ویکی‌پدیا (`| image = ...`)."""
    m = re.search(r"^\|\s*image\s*=\s*([^\n{}]+)", str(wikitext or ""), re.M | re.I)
    if not m:
        return None
    raw = m.group(1).strip()
    raw = re.sub(r"<!--.*?-->", "", raw).strip()
    if raw.startswith("[["):
        raw = raw.lstrip("[").split("|", 1)[0].rstrip("]").strip()
    else:
        raw = raw.split("|", 1)[0].strip()
    raw = re.sub(r"^(?:File|Image):", "", raw, flags=re.I).strip()
    if not raw or raw.lower().endswith((".svg", ".ogg", ".webm")):
        return None
    return raw


def filter_thesportsdb_soccer_photo(
    payload: dict[str, Any] | None,
    name_en: str | None = None,
) -> str | None:
    """
    Extract a Soccer player photo.

    When name_en is supplied, results must match the requested player.
    Multiple distinct matching player IDs are rejected as ambiguous.
    Omitting name_en preserves the legacy Soccer-only filter behavior.
    """
    if not isinstance(payload, dict):
        return None

    matches: dict[str, str] = {}

    for player in payload.get("player") or []:
        if not isinstance(player, dict):
            continue

        if str(player.get("strSport") or "").strip().lower() != "soccer":
            continue

        if name_en is not None:
            candidate_name = str(player.get("strPlayer") or "").strip()
            if not candidate_name:
                continue
            if not _title_matches_player(candidate_name, name_en):
                continue

        image_url = ""
        for field in ("strCutout", "strRender", "strThumb"):
            value = str(player.get(field) or "").strip()
            if value.startswith("https://"):
                image_url = value
                break

        if not image_url:
            continue

        if name_en is None:
            return image_url

        player_id = str(
            player.get("idPlayer") or player.get("id") or ""
        ).strip()

        # When no provider ID exists, different image URLs are treated
        # as distinct candidates rather than silently choosing the first.
        identity = player_id or f"url:{image_url}"
        matches.setdefault(identity, image_url)

    if len(matches) != 1:
        return None

    return next(iter(matches.values()))




def extract_espn_roster_athletes(payload: dict[str, Any] | None) -> list[dict[str, Any]]:
    """استخراج فهرست بازیکنان از پاسخ‌های ESPN (`teams?enable=roster` و `summary?event=...` `rosters[].roster[]`)."""
    if not isinstance(payload, dict):
        return []
    raw_lists: list[Any] = []
    if isinstance(payload.get("athletes"), list):
        raw_lists.append(payload["athletes"])
    team_obj = payload.get("team")
    if isinstance(team_obj, dict) and isinstance(team_obj.get("athletes"), list):
        raw_lists.append(team_obj["athletes"])
    for r_block in payload.get("rosters") or []:
        if not isinstance(r_block, dict):
            continue
        t_abbr = str(((r_block.get("team") or {}).get("abbreviation")) or "").strip().upper()
        for r_item in r_block.get("roster") or []:
            if not isinstance(r_item, dict):
                continue
            ath = r_item.get("athlete")
            if isinstance(ath, dict):
                ath_copy = dict(ath)
                if t_abbr and not ath_copy.get("_team_abbr"):
                    ath_copy["_team_abbr"] = t_abbr
                raw_lists.append([ath_copy])

    out: list[dict[str, Any]] = []
    seen_ids: set[str] = set()
    for lst in raw_lists:
        for item in lst:
            if not isinstance(item, dict):
                continue
            if isinstance(item.get("items"), list):
                for sub in item["items"]:
                    if isinstance(sub, dict):
                        sid = str(sub.get("id") or sub.get("fullName") or sub.get("displayName") or "")
                        if sid and sid not in seen_ids:
                            seen_ids.add(sid)
                            out.append(sub)
            else:
                sid = str(item.get("id") or item.get("fullName") or item.get("displayName") or "")
                if sid and sid not in seen_ids:
                    seen_ids.add(sid)
                    out.append(item)
    return out


def parse_understat_players_payload(players_list: Any) -> list[dict[str, Any]]:
    """پارس لیست بازیکنان Understat (`getLeagueData` یا `playersData`) به رکوردهای استاندارد مرحله ۲."""
    if not isinstance(players_list, list):
        return []
    out: list[dict[str, Any]] = []
    for p in players_list:
        if not isinstance(p, dict):
            continue
        full = str(p.get("player_name") or "").strip()
        if not full:
            continue
        team_raw = str(p.get("team_title") or "").split(",")[0].strip()
        pos_raw = str(p.get("position") or "").split()[0].strip().upper() if p.get("position") else ""
        out.append({
            "name_en": full,
            "team": team_raw,
            "position": pos_raw,
        })
    return out


def parse_football_data_teams_squad(payload: dict[str, Any] | None) -> list[dict[str, Any]]:
    """پارس اسکواد کامل تیم‌های یک لیگ از Football-Data.org (`/v4/competitions/{code}/teams`)."""
    if not isinstance(payload, dict):
        return []
    out: list[dict[str, Any]] = []
    for team in payload.get("teams") or []:
        if not isinstance(team, dict):
            continue
        tla = str(team.get("tla") or team.get("shortName") or team.get("name") or "").strip()
        for pl in team.get("squad") or []:
            if not isinstance(pl, dict):
                continue
            full = str(pl.get("name") or "").strip()
            if not full:
                continue
            pos = str(pl.get("position") or "").strip()
            out.append({"name_en": full, "team": tla, "position": pos})
    return out


def _fetch_understat_league_players(lg: str) -> list[dict[str, Any]]:
    """دریافت تمام بازیکنان فعال یک لیگ از Understat XHR (`/getLeagueData/{slug}/{yr}`) با پشتیبان HTML و Browser UA."""
    slug = UNDERSTAT_LEAGUE_SLUGS.get(lg)
    if not slug:
        return []
    now = datetime.now(timezone.utc)
    cur_yr = now.year if now.month >= 7 else now.year - 1
    years: list[int] = []
    for y in (cur_yr, cur_yr - 1, 2025, 2024):
        if y not in years:
            years.append(y)
    for yr in years[:3]:
        xhr_url = f"https://understat.com/getLeagueData/{slug}/{yr}"
        j = _http_get_json(
            xhr_url,
            extra_headers={
                "X-Requested-With": "XMLHttpRequest",
                "Referer": f"https://understat.com/league/{slug}/{yr}",
                "Accept": "application/json, text/javascript, */*; q=0.01",
                "Accept-Language": "en-US,en;q=0.9",
            },
        )
        if isinstance(j, dict) and j.get("players"):
            parsed = parse_understat_players_payload(j["players"])
            if parsed:
                return parsed

        st, raw, _ = _http_get_bytes(
            f"https://understat.com/league/{slug}/{yr}",
            extra_headers={"Accept-Language": "en-US,en;q=0.9"},
        )
        if st == 200 and raw:
            html_txt = raw.decode("utf-8", errors="replace")
            m = re.search(r"playersData\s*=\s*JSON\.parse\('([^']+)'\)", html_txt)
            if m:
                try:
                    decoded = codecs.decode(m.group(1), "unicode_escape")
                    parsed = parse_understat_players_payload(json.loads(decoded))
                    if parsed:
                        return parsed
                except Exception:
                    pass
    return []


def _fetch_football_data_league_players(lg: str, api_key: str) -> list[dict[str, Any]]:
    code = FOOTBALL_DATA_CODES.get(lg)
    if not code or not api_key:
        return []
    j = _http_get_json(
        f"https://api.football-data.org/v4/competitions/{code}/teams",
        extra_headers={"X-Auth-Token": api_key},
    )
    return parse_football_data_teams_squad(j)


def build_fpl_photo_index_from_payload(data: dict[str, Any] | None) -> dict[str, list[int]]:
    """ساخت ایندکس چندکلیدی FPL (`name_norm`, `name_norm::TEAM`, `surname::TEAM`) با هر دو کد `code` و `photo`."""
    out: dict[str, list[int]] = {}
    if not isinstance(data, dict):
        return out

    team_short_by_id: dict[int, str] = {}
    for t in data.get("teams") or []:
        if isinstance(t, dict) and t.get("id") and t.get("short_name"):
            team_short_by_id[int(t["id"])] = str(t["short_name"]).strip().upper()

    def _put(key: str, codes: list[int], *, overwrite: bool = False) -> None:
        if not key or not codes:
            return
        if overwrite or key not in out:
            out[key] = list(codes)

    for el in data.get("elements") or []:
        if not isinstance(el, dict):
            continue
        codes: list[int] = []
        if el.get("code"):
            try:
                codes.append(int(el["code"]))
            except (TypeError, ValueError):
                pass
        photo_digits = re.sub(r"\D+", "", str(el.get("photo") or ""))
        if photo_digits:
            pnum = int(photo_digits)
            if pnum not in codes:
                codes.append(pnum)
        if not codes:
            continue

        first = str(el.get("first_name") or "").strip()
        second = str(el.get("second_name") or "").strip()
        full = f"{first} {second}".strip()
        web = str(el.get("web_name") or "").strip()
        team_short = team_short_by_id.get(int(el.get("team") or 0), "")

        nf = _norm_name(full)
        ns = _norm_name(second)
        nw = _norm_name(web)
        if team_short:
            if nf:
                _put(f"{nf}::{team_short}", codes, overwrite=True)
            if ns:
                _put(f"{ns}::{team_short}", codes)
            if nw:
                _put(f"{nw}::{team_short}", codes)
        if nf:
            _put(nf, codes)
        if nw:
            _put(nw, codes)
    return out


def _build_fpl_photo_index() -> dict[str, list[int]]:
    """دریافت نقشهٔ `name_norm -> [photo_codes]` از API رسمی FPL (یک درخواست واحد برای کل لیگ برتر)."""
    data = _http_get_json("https://fantasy.premierleague.com/api/bootstrap-static/")
    return build_fpl_photo_index_from_payload(data)


def _lookup_fpl_codes(name_en: str, team: str, fpl_idx: dict[str, Any]) -> list[int]:
    nf = _norm_name(name_en)
    tm = str(team or "").strip().upper()
    parts = nf.split()
    keys: list[str] = []
    if tm and nf:
        keys.append(f"{nf}::{tm}")
    if nf:
        keys.append(nf)
    if tm and len(parts) >= 2:
        keys.append(f"{parts[-1]}::{tm}")
        if len(parts) >= 3:
            keys.append(f"{' '.join(parts[-2:])}::{tm}")

    seen: list[int] = []
    for k in keys:
        val = fpl_idx.get(k)
        if isinstance(val, int) and val not in seen:
            seen.append(val)
        elif isinstance(val, list):
            for c in val:
                if isinstance(c, int) and c not in seen:
                    seen.append(c)
    return seen


def _download_fpl_code(code: int) -> tuple[bytes, str, str] | None:
    for url in (
        f"https://resources.premierleague.com/premierleague/photos/players/250x250/p{code}.png",
        f"https://resources.premierleague.com/premierleague25/photos/players/110x140/{code}.png",
    ):
        st, data, ctype = _http_get_bytes(url)
        ext = _is_valid_image(data, ctype) if st == 200 else None
        if ext:
            return data, ext, "fpl_cutout"
    return None


def _fetch_from_fpl(
    name_en: str,
    fpl_idx: dict[str, Any],
    *,
    team: str = "",
    exclude_codes: set[int] | None = None,
) -> tuple[bytes, str, str] | None:
    codes = _lookup_fpl_codes(name_en, team, fpl_idx)
    if not codes:
        return None

    excluded = exclude_codes if exclude_codes is not None else set()
    for code in codes:
        if code in excluded:
            continue
        got = _download_fpl_code(code)
        if got is not None:
            return got
    return None


def filter_espn_soccer_athlete(
    payload: dict[str, Any] | None,
    name_en: str,
) -> tuple[str | None, str | None]:
    """استخراج `(athlete_id, image_url)` از خروجی جستجوی ESPN با فیلتر اکید Association Football (`soccer`)."""
    if not isinstance(payload, dict):
        return None, None

    candidates: list[dict[str, Any]] = []
    for item in payload.get("items") or []:
        if isinstance(item, dict):
            candidates.append(item)
    for res in payload.get("results") or []:
        if not isinstance(res, dict):
            continue
        for c in res.get("contents") or []:
            if isinstance(c, dict):
                candidates.append(c)

    for item in candidates:
        sport = str(item.get("sport") or "").strip().lower()
        uid = str(item.get("uid") or "").strip().lower()
        link = str((item.get("link") or {}).get("web") if isinstance(item.get("link"), dict) else item.get("link") or "").lower()
        is_soccer = sport == "soccer" or uid.startswith("s:600~") or "/soccer/" in link
        if not is_soccer:
            continue
        disp = str(item.get("displayName") or item.get("name") or "").strip()
        if not disp or not _title_matches_player(disp, name_en):
            continue
        raw_id = str(item.get("id") or "").strip()
        if not raw_id and "~a:" in uid:
            raw_id = uid.split("~a:", 1)[1].split("~", 1)[0]
        raw_id = re.sub(r"\D+", "", raw_id)
        img = item.get("image")
        img_url = str(img.get("default") or img.get("url") or "") if isinstance(img, dict) else str(img or "")
        if not img_url.startswith("https://"):
            img_url = ""
        if raw_id or img_url:
            return (raw_id or None), (img_url or None)
    return None, None


def _fetch_from_espn_search(
    name_en: str,
    *,
    known_404_urls: set[str] | None = None,
) -> tuple[bytes, str, str] | None:
    queries = [name_en]
    ascii_q = _norm_name(name_en)
    if ascii_q and ascii_q.lower() != name_en.strip().lower():
        queries.append(ascii_q)

    not_found_urls = known_404_urls if known_404_urls is not None else set()

    for q_text in queries:
        q = urllib.parse.quote(q_text)
        payload = _http_get_json(
            f"https://site.web.api.espn.com/apis/common/v3/search?query={q}&limit=5&type=player"
        )
        aid, direct_img = filter_espn_soccer_athlete(payload, name_en)
        urls: list[str] = []
        if aid:
            urls.append(f"https://a.espncdn.com/combiner/i?img=/i/headshots/soccer/players/full/{aid}.png&w=250&h=250")
        if direct_img:
            urls.append(direct_img)
        for url in urls:
            if url in not_found_urls:
                continue
            st, data, ctype = _http_get_bytes(url)
            if st == 404:
                not_found_urls.add(url)
            ext = _is_valid_image(data, ctype) if st == 200 else None
            if ext:
                return data, ext, "espn_search"
    return None


def _fetch_from_fotmob(name_en: str) -> tuple[bytes, str, str] | None:
    q = urllib.parse.quote(name_en)
    suggestions = _http_get_json(
        f"https://www.fotmob.com/api/search/suggest?term={q}"
    )
    if not isinstance(suggestions, list):
        return None

    matches: dict[str, dict[str, Any]] = {}

    for group in suggestions:
        if not isinstance(group, dict):
            continue

        for item in group.get("suggestions") or []:
            if not isinstance(item, dict):
                continue
            if item.get("type") != "player" or not item.get("id"):
                continue

            candidate_name = str(
                item.get("name")
                or item.get("title")
                or item.get("shortName")
                or ""
            ).strip()

            if not candidate_name:
                continue

            if not _title_matches_player(candidate_name, name_en):
                continue

            player_id = str(item["id"]).strip()
            if player_id:
                matches.setdefault(player_id, item)

    # Do not guess when FotMob returns multiple matching player IDs.
    if len(matches) != 1:
        return None

    player_id = next(iter(matches))
    url = (
        "https://images.fotmob.com/image_resources/"
        f"playerimages/{urllib.parse.quote(player_id)}.png"
    )

    status, data, content_type = _http_get_bytes(url)
    ext = _is_valid_image(data, content_type) if status == 200 else None

    return (data, ext, "fotmob_cdn") if ext else None




def _fetch_from_wikidata_p18(qid: str) -> tuple[bytes, str, str] | None:
    if not qid or not re.fullmatch(r"Q\d+", qid):
        return None
    wb = _http_get_json(
        f"https://www.wikidata.org/w/api.php?action=wbgetentities&ids={qid}&props=claims&format=json"
    )
    claims = (((wb or {}).get("entities") or {}).get(qid) or {}).get("claims") or {}
    p18 = claims.get("P18") or []
    for claim in p18:
        fname = str((((claim or {}).get("mainsnak") or {}).get("datavalue") or {}).get("value") or "").strip()
        if not fname or fname.lower().endswith((".svg", ".ogg", ".webm")):
            continue
        url = f"https://commons.wikimedia.org/wiki/Special:FilePath/{urllib.parse.quote(fname)}?width=360"
        st, data, ctype = _http_get_bytes(url)
        ext = _is_valid_image(data, ctype) if st == 200 else None
        if ext:
            return data, ext, "wikidata_p18"
    return None


def _fetch_from_wikipedia_infobox(
    name_en: str,
    *,
    fast: bool = False,
    league: str = "",
) -> tuple[bytes, str, str] | None:
    combined_used = False
    combined_pages: list[dict[str, Any]] = []

    if not fast:
        search_text = f"{name_en} footballer"
        combined_params = {
            "action": "query",
            "list": "search",
            "srsearch": search_text,
            "srlimit": "3",
            "generator": "search",
            "gsrsearch": search_text,
            "gsrlimit": "3",
            "prop": "pageimages|pageprops",
            "pithumbsize": "360",
            "piprop": "thumbnail",
            "ppprop": "wikibase_item",
            "format": "json",
        }
        combined_url = (
            "https://en.wikipedia.org/w/api.php?"
            + urllib.parse.urlencode(combined_params)
        )
        combined_payload = _http_get_json(combined_url)

        combined_query = (
            combined_payload.get("query")
            if isinstance(combined_payload, dict)
            else None
        )
        raw_pages = (
            combined_query.get("pages")
            if isinstance(combined_query, dict)
            else None
        )
        combined_hits = (
            combined_query.get("search")
            if isinstance(combined_query, dict)
            else None
        )

        matched_list_titles = (
            {
                str(hit.get("title") or "")
                for hit in combined_hits
                if isinstance(hit, dict)
                and _title_matches_player(
                    str(hit.get("title") or ""), name_en
                )
            }
            if isinstance(combined_hits, list)
            else set()
        )

        matched_generator_titles = (
            {
                str(page.get("title") or "")
                for page in raw_pages.values()
                if isinstance(page, dict)
                and _title_matches_player(
                    str(page.get("title") or ""), name_en
                )
            }
            if isinstance(raw_pages, dict)
            else set()
        )

        combined_valid = (
            isinstance(combined_payload, dict)
            and not combined_payload.get("error")
            and isinstance(combined_query, dict)
            and isinstance(combined_hits, list)
            and isinstance(raw_pages, dict)
            and all(
                isinstance(page, dict)
                for page in raw_pages.values()
            )
            and matched_list_titles == matched_generator_titles
        )

        if combined_valid:
            combined_used = True

            if isinstance(raw_pages, dict):
                combined_pages = [
                    page for page in raw_pages.values()
                    if isinstance(page, dict)
                ]

            combined_pages.sort(
                key=lambda page: int(page.get("index") or 99)
            )
            pages_by_title = {
                str(page.get("title") or ""): page
                for page in combined_pages
            }

            # Preserve the old list=search order and identity filter.
            # Use embedded revisions; fetch only missing revisions separately.
            for hit in combined_hits:
                if not isinstance(hit, dict):
                    continue

                matched_title = str(hit.get("title") or "")
                if not _title_matches_player(matched_title, name_en):
                    continue

                page = pages_by_title.get(matched_title)
                revisions = (page or {}).get("revisions") or []

                if revisions:
                    wikitext = str(revisions[0].get("*") or "")
                else:
                    title = urllib.parse.quote(matched_title)
                    revision_payload = _http_get_json(
                        "https://en.wikipedia.org/w/api.php"
                        "?action=query&prop=revisions&rvprop=content"
                        f"&rvsection=0&titles={title}&format=json"
                    )
                    revision_pages = (
                        ((revision_payload or {}).get("query") or {})
                        .get("pages") or {}
                    )
                    wikitext = ""
                    for revision_page in revision_pages.values():
                        revision_list = (
                            revision_page.get("revisions") or []
                        )
                        if revision_list:
                            wikitext = str(
                                revision_list[0].get("*") or ""
                            )
                            break

                filename = parse_wikipedia_infobox_image(wikitext)
                if not filename:
                    continue

                encoded_file = urllib.parse.quote(f"File:{filename}")
                info = _http_get_json(
                    "https://en.wikipedia.org/w/api.php"
                    f"?action=query&titles={encoded_file}"
                    "&prop=imageinfo&iiprop=url&iiurlwidth=360&format=json"
                )

                for info_page in (
                    ((info or {}).get("query") or {})
                    .get("pages", {}).values()
                ):
                    image_info = (
                        info_page.get("imageinfo") or [{}]
                    )[0]
                    image_url = str(
                        image_info.get("thumburl")
                        or image_info.get("url")
                        or ""
                    )
                    if image_url.startswith("https://"):
                        status, data, content_type = _http_get_bytes(
                            image_url
                        )
                        ext = (
                            _is_valid_image(data, content_type)
                            if status == 200 else None
                        )
                        if ext:
                            return data, ext, "wikipedia_infobox"

        else:
            # Combined request failed or was structurally incomplete.
            # Retain the original legacy sequence unchanged.
            q_en = urllib.parse.quote(name_en)
            search = _http_get_json(
                "https://en.wikipedia.org/w/api.php"
                f"?action=query&list=search&srsearch={q_en}%20footballer"
                "&srlimit=3&format=json"
            )
            hits = (
                ((search or {}).get("query") or {}).get("search") or []
            )
            matched_hits = [
                hit for hit in hits
                if _title_matches_player(
                    str(hit.get("title") or ""), name_en
                )
            ]

            for hit in matched_hits:
                title = urllib.parse.quote(
                    str(hit.get("title") or "")
                )
                revision_payload = _http_get_json(
                    "https://en.wikipedia.org/w/api.php"
                    "?action=query&prop=revisions&rvprop=content"
                    f"&rvsection=0&titles={title}&format=json"
                )
                pages = (
                    ((revision_payload or {}).get("query") or {})
                    .get("pages") or {}
                )
                wikitext = ""
                for page in pages.values():
                    revisions = page.get("revisions") or []
                    if revisions:
                        wikitext = str(
                            revisions[0].get("*") or ""
                        )
                        break

                filename = parse_wikipedia_infobox_image(wikitext)
                if not filename:
                    continue

                encoded_file = urllib.parse.quote(f"File:{filename}")
                info = _http_get_json(
                    "https://en.wikipedia.org/w/api.php"
                    f"?action=query&titles={encoded_file}"
                    "&prop=imageinfo&iiprop=url&iiurlwidth=360&format=json"
                )

                for page in (
                    ((info or {}).get("query") or {})
                    .get("pages", {}).values()
                ):
                    image_info = (page.get("imageinfo") or [{}])[0]
                    image_url = str(
                        image_info.get("thumburl")
                        or image_info.get("url")
                        or ""
                    )
                    if image_url.startswith("https://"):
                        status, data, content_type = _http_get_bytes(
                            image_url
                        )
                        ext = (
                            _is_valid_image(data, content_type)
                            if status == 200 else None
                        )
                        if ext:
                            return data, ext, "wikipedia_infobox"

    if fast:
        langs_list: list[tuple[str, str]] = [WIKI_LANG_QUERIES[0]]
        native = LEAGUE_NATIVE_WIKI.get(
            str(league or "").strip().lower()
        )
        if native and native not in langs_list:
            langs_list.append(native)
        langs: tuple[tuple[str, str], ...] = tuple(langs_list)
    else:
        langs = WIKI_LANG_QUERIES

    qids: list[str] = []

    for lang, keyword in langs:
        if combined_used and lang == "en":
            # The combined response already contains the English generator
            # results, in the same page-index order.
            pages = combined_pages
        else:
            query = urllib.parse.quote(f"{name_en} {keyword}")
            response = _http_get_json(
                f"https://{lang}.wikipedia.org/w/api.php"
                f"?action=query&generator=search&gsrsearch={query}"
                "&gsrlimit=3&prop=pageimages|pageprops"
                "&pithumbsize=360&piprop=thumbnail"
                "&ppprop=wikibase_item&format=json"
            )
            pages = list(
                ((response or {}).get("query") or {})
                .get("pages", {}).values()
            )
            pages.sort(
                key=lambda page: int(page.get("index") or 99)
            )

        for page in pages:
            title = str(page.get("title") or "")
            if not _title_matches_player(title, name_en):
                continue

            qid = str(
                (page.get("pageprops") or {}).get("wikibase_item") or ""
            )
            if qid and qid not in qids:
                qids.append(qid)

            thumbnail = str(
                (page.get("thumbnail") or {}).get("source") or ""
            )
            if (
                thumbnail.startswith("https://")
                and not thumbnail.lower().endswith(".svg.png")
            ):
                status, data, content_type = _http_get_bytes(thumbnail)
                ext = (
                    _is_valid_image(data, content_type)
                    if status == 200 else None
                )
                if ext:
                    return data, ext, f"wikipedia_{lang}_pageimage"

    if not fast:
        for qid in qids[:2]:
            wikidata_result = _fetch_from_wikidata_p18(qid)
            if wikidata_result is not None:
                return wikidata_result

    return None


def _fetch_from_thesportsdb(name_en: str) -> tuple[bytes, str, str] | None:
    queries = [name_en]
    ascii_q = _norm_name(name_en)
    if ascii_q and ascii_q.lower() != name_en.strip().lower():
        queries.append(ascii_q)
    for q_text in queries:
        q = urllib.parse.quote(q_text)
        payload = _http_get_json(f"https://www.thesportsdb.com/api/v1/json/123/searchplayers.php?p={q}")
        img_url = filter_thesportsdb_soccer_photo(payload, name_en)
        expected_sha256 = THESPORTSDB_APPROVED_IMAGE_SHA256_BY_URL.get(
            img_url or ""
        )
        if not img_url or not expected_sha256:
            continue

        st, data, ctype = _http_get_bytes(img_url)
        ext = _is_valid_image(data, ctype) if st == 200 else None
        actual_sha256 = hashlib.sha256(data).hexdigest() if ext else None

        if (
            ext
            and actual_sha256 == expected_sha256.strip().lower()
        ):
            return data, ext, "thesportsdb_soccer"
    return None


def load_stage1_key_players() -> list[dict[str, Any]]:
    """مرحله ۱: بارگذاری تمام ۲۷۱ بازیکن مهم تمام ۷ لیگ از `config/glossary_fa.json`."""
    raw = json.loads(GLOSSARY_PATH.read_text(encoding="utf-8"))
    out: list[dict[str, Any]] = []
    for p in raw.get("players") or []:
        if not isinstance(p, dict) or not p.get("name_en"):
            continue
        out.append({
            "id": str(p.get("id") or _slugify(p["name_en"])),
            "name_en": str(p["name_en"]).strip(),
            "name_fa": str(p.get("name_fa") or p["name_en"]).strip(),
            "team": str(p.get("team") or "").upper(),
            "position": str(p.get("position") or "").upper(),
            "aliases": list(p.get("aliases") or []),
            "stage": 1,
        })
    return out


def _fetch_espn_match_rosters(lg: str, event_id: str) -> tuple[str, list[dict[str, Any]]]:
    summary = _http_get_json(
        f"https://site.api.espn.com/apis/site/v2/sports/soccer/{lg}/summary?event={event_id}"
    )
    return lg, extract_espn_roster_athletes(summary)


def discover_stage2_all_league_players(
    existing_ids: set[str],
    existing_norm_names: set[str] | None = None,
    *,
    leagues: tuple[str, ...] = ESPN_SOCCER_LEAGUES,
    include_fpl: bool = True,
    workers: int = 8,
) -> list[dict[str, Any]]:
    """مرحله ۲: کشف بازیکنان فعال ۷ لیگ از FPL + Understat + Football-Data.org + ESPN Match Rosters."""
    out: list[dict[str, Any]] = []
    seen_norm: set[str] = set(existing_norm_names or set())
    seen_ids: set[str] = set(existing_ids)
    fd_key = _read_env_key("FOOTBALL_DATA_API_KEY")

    def _add_player(
        full: str,
        *,
        team: str,
        league: str,
        position: str = "",
        aliases: list[str] | None = None,
        fpl_code: int | None = None,
        espn_id: str = "",
        headshot_url: str = "",
    ) -> bool:
        nk = _norm_name(full)
        slug = _slugify(full)
        if not nk or nk in seen_norm or slug in seen_ids:
            return False
        seen_norm.add(nk)
        seen_ids.add(slug)
        entry: dict[str, Any] = {
            "id": slug,
            "name_en": full,
            "name_fa": full,
            "team": team,
            "league": league,
            "position": position,
            "aliases": aliases or [],
            "stage": 2,
        }
        if fpl_code:
            entry["fpl_code"] = fpl_code
        if espn_id:
            entry["espn_id"] = espn_id
        if headshot_url:
            entry["headshot_url"] = headshot_url
        out.append(entry)
        return True

    # 1) FPL (لیگ برتر انگلیس)
    if include_fpl and "eng.1" in leagues:
        fpl = _http_get_json("https://fantasy.premierleague.com/api/bootstrap-static/")
        fpl_added = 0
        if isinstance(fpl, dict):
            team_short_by_id = {
                int(t["id"]): str(t["short_name"]).strip().upper()
                for t in (fpl.get("teams") or [])
                if isinstance(t, dict) and t.get("id") and t.get("short_name")
            }
            for el in fpl.get("elements") or []:
                if not isinstance(el, dict):
                    continue
                full = f"{el.get('first_name', '')} {el.get('second_name', '')}".strip()
                if not full:
                    continue
                if _add_player(
                    full,
                    team=team_short_by_id.get(int(el.get("team") or 0), ""),
                    league="eng.1",
                    aliases=[str(el.get("web_name") or "").strip()] if el.get("web_name") else [],
                    fpl_code=int(el["code"]) if el.get("code") else None,
                ):
                    fpl_added += 1
        print(f"  [roster] fpl (eng.1): +{fpl_added} players")

    # 2) Understat (و پشتیبان Football-Data.org) برای ۴ لیگ دیگر اروپا
    needs_espn_fallback: list[str] = []
    for lg in leagues:
        if lg == "eng.1" and include_fpl:
            continue
        lg_added = 0
        src_used = "none"
        if lg in UNDERSTAT_LEAGUE_SLUGS:
            u_players = _fetch_understat_league_players(lg)
            if u_players:
                src_used = "understat"
                for p in u_players:
                    if _add_player(
                        p["name_en"],
                        team=p.get("team") or "",
                        league=lg,
                        position=p.get("position") or "",
                    ):
                        lg_added += 1
        if lg_added == 0 and fd_key and lg in FOOTBALL_DATA_CODES:
            fd_players = _fetch_football_data_league_players(lg, fd_key)
            if fd_players:
                src_used = "football_data"
                for p in fd_players:
                    if _add_player(
                        p["name_en"],
                        team=p.get("team") or "",
                        league=lg,
                        position=p.get("position") or "",
                    ):
                        lg_added += 1
        if lg_added > 0:
            print(f"  [roster] {src_used} ({lg}): +{lg_added} players")
        else:
            needs_espn_fallback.append(lg)

    # 3) ESPN Match Rosters برای UCL/UEL یا هر لیگی که از Understat/FD پر نشد
    if needs_espn_fallback:
        now = datetime.now(timezone.utc)
        d_end = now.strftime("%Y%m%d")
        d_start = (now - timedelta(days=90)).strftime("%Y%m%d")
        match_jobs: list[tuple[str, str]] = []
        for lg in needs_espn_fallback:
            sb_url = f"https://site.api.espn.com/apis/site/v2/sports/soccer/{lg}/scoreboard?dates={d_start}-{d_end}&limit=100"
            sb = _http_get_json(sb_url)
            evs = (sb or {}).get("events") or []
            if not evs:
                sb = _http_get_json(f"https://site.api.espn.com/apis/site/v2/sports/soccer/{lg}/scoreboard?limit=50")
                evs = (sb or {}).get("events") or []
            for ev in evs:
                ev_id = str(ev.get("id") or "").strip()
                if ev_id:
                    match_jobs.append((lg, ev_id))

        added_by_lg: dict[str, int] = {lg: 0 for lg in needs_espn_fallback}
        if match_jobs:
            with ThreadPoolExecutor(max_workers=max(1, workers)) as pool:
                futs = [pool.submit(_fetch_espn_match_rosters, lg, eid) for lg, eid in match_jobs[:90]]
                for fut in as_completed(futs):
                    lg, athletes = fut.result()
                    for ath in athletes:
                        full = str(ath.get("fullName") or ath.get("displayName") or "").strip()
                        if not full:
                            continue
                        hs = ath.get("headshot")
                        hs_url = str(hs.get("href") or "") if isinstance(hs, dict) else ""
                        if not hs_url.startswith("https://"):
                            hs_url = ""
                        if _add_player(
                            full,
                            team=str(ath.get("_team_abbr") or ""),
                            league=lg,
                            position=str((ath.get("position") or {}).get("abbreviation") or ""),
                            espn_id=str(ath.get("id") or ""),
                            headshot_url=hs_url,
                        ):
                            added_by_lg[lg] = added_by_lg.get(lg, 0) + 1
        for lg in needs_espn_fallback:
            print(f"  [roster] espn-matches ({lg}): +{added_by_lg.get(lg, 0)} players")

    return out


def fetch_one_player(
    entry: dict[str, Any],
    fpl_idx: dict[str, Any],
    *,
    force: bool = False,
    fast_stage2: bool = False,
) -> tuple[str, str | None, str | None]:
    """دانلود عکس یک بازیکن با زنجیره ۵منبعی (FPL ← ESPN Headshot/CDN/Search ← FotMob ← Wikipedia/Wikidata ← TheSportsDB)."""
    pid = str(entry["id"])
    name_en = str(entry["name_en"])
    team = str(entry.get("team") or "").upper()
    league = str(entry.get("league") or "")
    if not force:
        for ext in (".png", ".webp", ".jpg"):
            existing = OUT_DIR / f"{pid}{ext}"
            if existing.exists() and existing.stat().st_size >= MIN_PHOTO_BYTES:
                return pid, f"brand/player_photos/{pid}{ext}", "cached"

    res: tuple[bytes, str, str] | None = None
    attempted_fpl_codes: set[int] = set()
    attempted_espn_404_urls: set[str] = set()

    if entry.get("fpl_code"):
        try:
            direct_fpl_code = int(entry["fpl_code"])
            attempted_fpl_codes.add(direct_fpl_code)
            res = _download_fpl_code(direct_fpl_code)
        except (TypeError, ValueError):
            res = None

    if res is None:
        res = _fetch_from_fpl(
            name_en,
            fpl_idx,
            team=team,
            exclude_codes=attempted_fpl_codes,
        )
    if res is None and entry.get("headshot_url"):
        st, data, ctype = _http_get_bytes(str(entry["headshot_url"]))
        ext = _is_valid_image(data, ctype) if st == 200 else None
        if ext:
            res = (data, ext, "espn_headshot")
    if res is None and entry.get("espn_id"):
        url = f"https://a.espncdn.com/combiner/i?img=/i/headshots/soccer/players/full/{entry['espn_id']}.png&w=250&h=250"
        st, data, ctype = _http_get_bytes(url)
        if st == 404:
            attempted_espn_404_urls.add(url)
        ext = _is_valid_image(data, ctype) if st == 200 else None
        if ext:
            res = (data, ext, "espn_cdn")
    if res is None and not fast_stage2:
        res = _fetch_from_espn_search(
            name_en,
            known_404_urls=attempted_espn_404_urls,
        )
    if res is None:
        res = _fetch_from_fotmob(name_en)
    if res is None:
        res = _fetch_from_wikipedia_infobox(name_en, fast=fast_stage2, league=league)
    if res is None and not fast_stage2:
        res = _fetch_from_thesportsdb(name_en)

    if res is None:
        return pid, None, None

    data, ext, source = res
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    target = OUT_DIR / f"{pid}{ext}"
    target.write_bytes(data)
    return pid, f"brand/player_photos/{pid}{ext}", source


def merge_registry_entries(
    existing_players: list[dict[str, Any]],
    updated_by_id: dict[str, dict[str, Any]],
) -> list[dict[str, Any]]:
    """ادغام امن نتایج جدید در رجیستری فعلی تا اجراهای جزئی یا مرحله ۲ تک‌لیگی هیچ رکورد قبلی را پاک نکند."""
    merged: dict[str, dict[str, Any]] = {}
    for p in existing_players:
        if isinstance(p, dict) and p.get("id"):
            merged[str(p["id"])] = dict(p)

    for pid, upd in updated_by_id.items():
        if pid in merged:
            prev = merged[pid]
            combined = dict(prev)
            combined.update(upd)
            if not upd.get("file") and prev.get("file"):
                combined["file"] = prev["file"]
            if not upd.get("source") and prev.get("source"):
                combined["source"] = prev["source"]
            merged[pid] = combined
        else:
            merged[pid] = dict(upd)
    return list(merged.values())


def _save_registry(players: list[dict[str, Any]]) -> None:
    REGISTRY_PATH.write_text(
        json.dumps({"version": "0.86.6", "players": players}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="XGPedia Multi-Source Offline Player Photo Fetcher")
    ap.add_argument("--stage", type=int, choices=(1, 2), default=1, help="1=۲۷۱ بازیکن مهم کل لیگ‌ها | 2=تمام بازیکنان تمام لیگ‌ها")
    ap.add_argument(
        "--leagues",
        default="",
        help="فیلتر لیگ‌های مرحله ۲ با کاما (مثلاً esp.1,ita.1,ger.1,fra.1,uefa.champions,uefa.europa — خالی=همه ۷ لیگ)",
    )
    ap.add_argument("--only", default="", help="فقط شناسه‌های مشخص (مثلاً saka-ars,raya-ars)")
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--limit", type=int, default=0, help="حداکثر تعداد برای تست سریع (0=بدون محدودیت)")
    ap.add_argument("--deep", action="store_true", help="در مرحله ۲ نیز از جستجوی عمیق چندزبانه ویکی‌پدیا و TheSportsDB استفاده کن")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args(argv)

    existing_players: list[dict[str, Any]] = []
    if REGISTRY_PATH.exists():
        try:
            existing_players = json.loads(REGISTRY_PATH.read_text(encoding="utf-8")).get("players") or []
        except Exception:
            existing_players = []

    entries = load_stage1_key_players()
    if args.stage == 2:
        selected_leagues = (
            tuple(x.strip().lower() for x in args.leagues.split(",") if x.strip())
            if args.leagues
            else ESPN_SOCCER_LEAGUES
        )
        s1_ids = {e["id"] for e in entries}
        s1_norms = {_norm_name(e["name_en"]) for e in entries if e.get("name_en")}
        only_non_pl = bool(args.leagues) and ("eng.1" not in selected_leagues)
        print(f"Discovering Stage 2 rosters across {', '.join(selected_leagues)}...")
        s2 = discover_stage2_all_league_players(
            s1_ids,
            s1_norms,
            leagues=selected_leagues,
            include_fpl=(not only_non_pl),
            workers=max(1, args.workers),
        )
        print(f"Discovered {len(s2)} unique Stage 2 players (excluding {len(entries)} Stage 1 players).")
        entries = s2 if only_non_pl else (entries + s2)

    if args.only:
        only_set = {x.strip().lower() for x in args.only.split(",") if x.strip()}
        entries = [e for e in entries if e["id"].lower() in only_set]
    if args.limit > 0:
        entries = entries[: args.limit]

    fast_stage2 = (args.stage == 2) and (not args.deep)
    print(
        f"XGPedia Player Photos | stage={args.stage} | targets={len(entries)} | "
        f"workers={args.workers} | mode={'fast-stage2' if fast_stage2 else 'deep'}"
    )
    if args.dry_run:
        return 0

    fpl_idx = _build_fpl_photo_index()
    ok_cnt = 0
    done_cnt = 0
    by_id = {e["id"]: dict(e) for e in entries}

    with ThreadPoolExecutor(max_workers=max(1, args.workers)) as pool:
        futs = {
            pool.submit(
                fetch_one_player,
                e,
                fpl_idx,
                force=args.force,
                fast_stage2=(fast_stage2 and int(e.get("stage") or 1) == 2),
            ): e["id"]
            for e in entries
        }
        total = len(entries)
        for fut in as_completed(futs):
            pid, rel_path, src = fut.result()
            done_cnt += 1
            if rel_path:
                by_id[pid]["file"] = rel_path
                by_id[pid]["source"] = src
                ok_cnt += 1
                if src != "cached" or total <= 50:
                    print(f"  [OK] [{done_cnt}/{total}] {pid:28s} <- {src}")
            else:
                if total <= 300 or done_cnt % 25 == 0:
                    print(f"  [--] [{done_cnt}/{total}] {pid:28s} (not found)")
            if total > 300 and done_cnt % 200 == 0:
                print(f"  ... checkpoint {done_cnt}/{total} ({ok_cnt} ready)")
                _save_registry(merge_registry_entries(existing_players, by_id))

    final_players = merge_registry_entries(existing_players, by_id) if existing_players else list(by_id.values())
    _save_registry(final_players)
    print(f"Done: {ok_cnt}/{len(entries)} player photos ready in {OUT_DIR}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
