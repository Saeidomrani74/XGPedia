"""خط تولید چندمنبعی دانلود آفلاین عکس بازیکنان → `brand/player_photos/{id}.png` (فقط stdlib — بدون requests).

مطابق قانون دائمی ۱۰ (استراتژی چندمنبعی اجباری و صرفاً Association Football / Soccer):
  1. FPL / Premier League official cutouts (`resources.premierleague.com/.../p{code}.png`)
  2. FotMob CDN (`api/search/suggest` → `images.fotmob.com/image_resources/playerimages/{id}.png`)
  3. Wikipedia Section-0 Infobox (`| image =`) + `imageinfo` و Wikidata (`P18`) با User-Agent استاندارد ویکی‌مدیا
  4. ESPN Athlete CDN (`a.espncdn.com/combiner/i?img=/i/headshots/soccer/players/full/{espn_id}.png`)
  5. TheSportsDB v3 (`searchplayers.php` — `strCutout`/`strThumb` با فیلتر اکید `strSport == "Soccer"`)

دو مرحلهٔ اجرایی روی ویندوز:
  مرحله ۱ (بازیکنان مهم تمام ۷ لیگ — ۲۷۷ بازیکن در `glossary_fa.json`):
    python tools/fetch_player_photos.py --stage 1 --workers 4
  مرحله ۲ (گسترش به تمام بازیکنان فعال تمام ۷ لیگ از FPL + ESPN Rosters):
    python tools/fetch_player_photos.py --stage 2 --workers 4
"""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import json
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

UA = "XGPediaPlayerPhotoFetcher/1.0 (https://t.me/XGPedia; football-data-media) Python-urllib/3"
TIMEOUT = 15
MIN_PHOTO_BYTES = 1200

ESPN_SOCCER_LEAGUES = ("eng.1", "esp.1", "ita.1", "ger.1", "fra.1", "uefa.champions", "uefa.europa")


def _slugify(name: str) -> str:
    s = unicodedata.normalize("NFKD", str(name or "")).encode("ascii", "ignore").decode("ascii").lower()
    s = re.sub(r"[^a-z0-9]+", "-", s).strip("-")
    return s or "player"


def _norm_name(name: str) -> str:
    s = unicodedata.normalize("NFKD", str(name or "")).encode("ascii", "ignore").decode("ascii").lower()
    return " ".join(re.sub(r"[^a-z0-9\s]", " ", s).split())


def _http_get_bytes(url: str, *, timeout: int = TIMEOUT, accept: str = "*/*") -> tuple[int, bytes, str]:
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": accept})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            ctype = str(resp.headers.get("Content-Type") or "")
            return int(resp.status), resp.read(), ctype
    except Exception:
        return 0, b"", ""


def _http_get_json(url: str, *, timeout: int = TIMEOUT) -> Any:
    code, raw, _ = _http_get_bytes(url, timeout=timeout, accept="application/json")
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
    m = re.search(r"^\|\s*image\s*=\s*([^\n|{}]+)", str(wikitext or ""), re.M | re.I)
    if not m:
        return None
    raw = m.group(1).strip()
    raw = re.sub(r"<!--.*?-->", "", raw).strip()
    raw = re.sub(r"^(?:File|Image):", "", raw, flags=re.I).strip()
    if not raw or raw.lower().endswith((".svg", ".ogg", ".webm")):
        return None
    return raw


def filter_thesportsdb_soccer_photo(payload: dict[str, Any] | None) -> str | None:
    """استخراج URL عکس بازیکن از TheSportsDB با فیلتر اکید `strSport == 'Soccer'` (Association Football ONLY)."""
    if not isinstance(payload, dict):
        return None
    for p in payload.get("player") or []:
        if not isinstance(p, dict):
            continue
        if str(p.get("strSport") or "").strip().lower() != "soccer":
            continue
        for k in ("strCutout", "strRender", "strThumb"):
            u = str(p.get(k) or "").strip()
            if u.startswith("https://"):
                return u
    return None


def _build_fpl_photo_index() -> dict[str, int]:
    """دریافت نقشهٔ `name_norm -> photo_code` از API رسمی FPL (یک درخواست واحد برای کل لیگ برتر)."""
    data = _http_get_json("https://fantasy.premierleague.com/api/bootstrap-static/")
    out: dict[str, int] = {}
    if not isinstance(data, dict):
        return out
    for el in data.get("elements") or []:
        code = el.get("code")
        if not code:
            continue
        full = f"{el.get('first_name', '')} {el.get('second_name', '')}".strip()
        web = str(el.get("web_name") or "").strip()
        for nm in (full, web):
            nk = _norm_name(nm)
            if nk and nk not in out:
                out[nk] = int(code)
    return out


def _fetch_from_fpl(name_en: str, fpl_idx: dict[str, int]) -> tuple[bytes, str, str] | None:
    code = fpl_idx.get(_norm_name(name_en))
    if not code:
        return None
    url = f"https://resources.premierleague.com/premierleague/photos/players/250x250/p{code}.png"
    st, data, ctype = _http_get_bytes(url)
    ext = _is_valid_image(data, ctype) if st == 200 else None
    return (data, ext, "fpl_cutout") if ext else None


def _fetch_from_fotmob(name_en: str) -> tuple[bytes, str, str] | None:
    q = urllib.parse.quote(name_en)
    sug = _http_get_json(f"https://www.fotmob.com/api/search/suggest?term={q}")
    if not isinstance(sug, list):
        return None
    pid = None
    for group in sug:
        for item in (group.get("suggestions") or []) if isinstance(group, dict) else []:
            if isinstance(item, dict) and item.get("type") == "player" and item.get("id"):
                pid = str(item["id"])
                break
        if pid:
            break
    if not pid:
        return None
    url = f"https://images.fotmob.com/image_resources/playerimages/{pid}.png"
    st, data, ctype = _http_get_bytes(url)
    ext = _is_valid_image(data, ctype) if st == 200 else None
    return (data, ext, "fotmob_cdn") if ext else None


def _fetch_from_wikipedia_infobox(name_en: str) -> tuple[bytes, str, str] | None:
    q = urllib.parse.quote(name_en)
    search = _http_get_json(
        f"https://en.wikipedia.org/w/api.php?action=query&list=search&srsearch={q}%20footballer&srlimit=2&format=json"
    )
    hits = ((search or {}).get("query") or {}).get("search") or []
    if not hits:
        return None
    title = urllib.parse.quote(str(hits[0].get("title") or ""))
    rev = _http_get_json(
        f"https://en.wikipedia.org/w/api.php?action=query&prop=revisions&rvprop=content&rvsection=0&titles={title}&format=json"
    )
    pages = ((rev or {}).get("query") or {}).get("pages") or {}
    wikitext = ""
    for pg in pages.values():
        revs = pg.get("revisions") or []
        if revs:
            wikitext = str(revs[0].get("*") or "")
            break
    fname = parse_wikipedia_infobox_image(wikitext)
    if not fname:
        return None
    ft = urllib.parse.quote(f"File:{fname}")
    info = _http_get_json(
        f"https://en.wikipedia.org/w/api.php?action=query&titles={ft}&prop=imageinfo&iiprop=url&iiurlwidth=360&format=json"
    )
    for pg in ((info or {}).get("query") or {}).get("pages", {}).values():
        ii = (pg.get("imageinfo") or [{}])[0]
        img_url = str(ii.get("thumburl") or ii.get("url") or "")
        if img_url.startswith("https://"):
            st, data, ctype = _http_get_bytes(img_url)
            ext = _is_valid_image(data, ctype) if st == 200 else None
            if ext:
                return data, ext, "wikipedia_infobox"
    return None


def _fetch_from_thesportsdb(name_en: str) -> tuple[bytes, str, str] | None:
    q = urllib.parse.quote(name_en)
    payload = _http_get_json(f"https://www.thesportsdb.com/api/v1/json/3/searchplayers.php?p={q}")
    img_url = filter_thesportsdb_soccer_photo(payload)
    if not img_url:
        return None
    st, data, ctype = _http_get_bytes(img_url)
    ext = _is_valid_image(data, ctype) if st == 200 else None
    return (data, ext, "thesportsdb_soccer") if ext else None


def load_stage1_key_players() -> list[dict[str, Any]]:
    """مرحله ۱: بارگذاری تمام ۲۷۷ بازیکن مهم تمام ۷ لیگ از `config/glossary_fa.json`."""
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


def discover_stage2_all_league_players(existing_ids: set[str]) -> list[dict[str, Any]]:
    """مرحله ۲: کشف خودکار تمام بازیکنان فعال ۷ لیگ از FPL bootstrap و فهرست تیم‌های ESPN Soccer."""
    out: list[dict[str, Any]] = []
    seen_norm: set[str] = set()

    # 1) تمام بازیکنان FPL (لیگ برتر انگلیس)
    fpl = _http_get_json("https://fantasy.premierleague.com/api/bootstrap-static/")
    if isinstance(fpl, dict):
        for el in fpl.get("elements") or []:
            full = f"{el.get('first_name', '')} {el.get('second_name', '')}".strip()
            if not full:
                continue
            nk = _norm_name(full)
            slug = _slugify(full)
            if nk in seen_norm or slug in existing_ids:
                continue
            seen_norm.add(nk)
            out.append({
                "id": slug,
                "name_en": full,
                "name_fa": full,
                "team": "",
                "position": "",
                "aliases": [str(el.get("web_name") or "").strip()] if el.get("web_name") else [],
                "fpl_code": int(el["code"]) if el.get("code") else None,
                "stage": 2,
            })

    # 2) فهرست تیم‌های هر ۷ لیگ از ESPN Soccer (صرفاً Association Football)
    for lg in ESPN_SOCCER_LEAGUES:
        teams_js = _http_get_json(f"https://site.api.espn.com/apis/site/v2/sports/soccer/{lg}/teams")
        sports = (teams_js or {}).get("sports") or []
        leagues = (sports[0].get("leagues") or []) if sports else []
        teams = (leagues[0].get("teams") or []) if leagues else []
        for tw in teams:
            t_id = ((tw.get("team") or {}).get("id")) if isinstance(tw, dict) else None
            if not t_id:
                continue
            ros = _http_get_json(f"https://site.api.espn.com/apis/site/v2/sports/soccer/{lg}/teams/{t_id}/roster")
            for ath in (ros or {}).get("athletes") or []:
                full = str(ath.get("fullName") or ath.get("displayName") or "").strip()
                if not full:
                    continue
                nk = _norm_name(full)
                slug = _slugify(full)
                if nk in seen_norm or slug in existing_ids:
                    continue
                seen_norm.add(nk)
                out.append({
                    "id": slug,
                    "name_en": full,
                    "name_fa": full,
                    "team": "",
                    "position": str((ath.get("position") or {}).get("abbreviation") or ""),
                    "aliases": [],
                    "espn_id": str(ath.get("id") or ""),
                    "stage": 2,
                })
    return out


def fetch_one_player(
    entry: dict[str, Any],
    fpl_idx: dict[str, int],
    *,
    force: bool = False,
) -> tuple[str, str | None, str | None]:
    """دانلود عکس یک بازیکن با زنجیره ۵منبعی (FPL ← ESPN CDN ← FotMob ← Wikipedia Infobox ← TheSportsDB Soccer)."""
    pid = str(entry["id"])
    name_en = str(entry["name_en"])
    if not force:
        for ext in (".png", ".webp", ".jpg"):
            existing = OUT_DIR / f"{pid}{ext}"
            if existing.exists() and existing.stat().st_size >= MIN_PHOTO_BYTES:
                return pid, f"brand/player_photos/{pid}{ext}", "cached"

    # 1) FPL Cutout
    res = _fetch_from_fpl(name_en, fpl_idx)
    # 2) ESPN Athlete CDN (اگر espn_id موجود باشد)
    if res is None and entry.get("espn_id"):
        url = f"https://a.espncdn.com/combiner/i?img=/i/headshots/soccer/players/full/{entry['espn_id']}.png&w=250&h=250"
        st, data, ctype = _http_get_bytes(url)
        ext = _is_valid_image(data, ctype) if st == 200 else None
        if ext:
            res = (data, ext, "espn_cdn")
    # 3) FotMob CDN
    if res is None:
        res = _fetch_from_fotmob(name_en)
    # 4) Wikipedia Section-0 Infobox
    if res is None:
        res = _fetch_from_wikipedia_infobox(name_en)
    # 5) TheSportsDB (Soccer only)
    if res is None:
        res = _fetch_from_thesportsdb(name_en)

    if res is None:
        return pid, None, None

    data, ext, source = res
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    target = OUT_DIR / f"{pid}{ext}"
    target.write_bytes(data)
    return pid, f"brand/player_photos/{pid}{ext}", source


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="XGPedia Multi-Source Offline Player Photo Fetcher")
    ap.add_argument("--stage", type=int, choices=(1, 2), default=1, help="1=۲۷۷ بازیکن مهم کل لیگ‌ها | 2=تمام بازیکنان تمام لیگ‌ها")
    ap.add_argument("--only", default="", help="فقط شناسه‌های مشخص (مثلاً saka-ars,raya-ars)")
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--limit", type=int, default=0, help="حداکثر تعداد برای تست سریع (0=بدون محدودیت)")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args(argv)

    entries = load_stage1_key_players()
    if args.stage == 2:
        s2 = discover_stage2_all_league_players({e["id"] for e in entries})
        entries.extend(s2)

    if args.only:
        only_set = {x.strip().lower() for x in args.only.split(",") if x.strip()}
        entries = [e for e in entries if e["id"].lower() in only_set]
    if args.limit > 0:
        entries = entries[: args.limit]

    print(f"XGPedia Player Photos | stage={args.stage} | targets={len(entries)} | workers={args.workers}")
    if args.dry_run:
        return 0

    fpl_idx = _build_fpl_photo_index()
    ok_cnt = 0
    by_id = {e["id"]: dict(e) for e in entries}

    with ThreadPoolExecutor(max_workers=max(1, args.workers)) as pool:
        futs = {pool.submit(fetch_one_player, e, fpl_idx, force=args.force): e["id"] for e in entries}
        for fut in as_completed(futs):
            pid, rel_path, src = fut.result()
            if rel_path:
                by_id[pid]["file"] = rel_path
                by_id[pid]["source"] = src
                ok_cnt += 1
                print(f"  [OK] {pid:28s} <- {src}")
            else:
                print(f"  [--] {pid:28s} (not found)")

    REGISTRY_PATH.write_text(
        json.dumps({"version": "0.83.0", "players": list(by_id.values())}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(f"Done: {ok_cnt}/{len(entries)} player photos ready in {OUT_DIR}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
