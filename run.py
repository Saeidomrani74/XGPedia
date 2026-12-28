"""run.py — درگاه واحد خط فرمان (نسخهٔ ۸).

منابع داده پس از قطع دسترسی پلن رایگان API-Football به فصل‌های جاری:
  - football-data.co.uk (CSV هفتگی): xG + شوت + کرنر مسابقه‌ها — بدون کلید
  - football-data.org (API v4): بازی‌های پیش‌رو + جدول — توکن رایگان

نکتهٔ خروجی ترمینال: همهٔ پیام‌های چاپ‌شده عمداً انگلیسی/ASCII است، چون کنسول
ویندوز (cmd) متن راست‌به‌چپ را درست شکل نمی‌دهد (فارسی جدا و برعکس دیده می‌شود).
اسناد و گزارش‌های فایل (مثل docs/provider-test.md) فارسی می‌مانند.

نمونه‌های اجرا:
  python run.py init                              # ساخت پایگاه داده
  python run.py sync-results                      # دانلود CSV فصل جاری → DB
  python run.py sync-results --season 2025        # فصل قبل (بدون xG — فقط آمار)
  python run.py fixtures --days 7                 # بازی‌های پیش‌رو (نیازمند توکن fdo)
  python run.py facts --fixture "fdcouk:2026-11-08:Manchester United:Aston Villa"
  python run.py status                            # تازگی داده و آمار DB
  python run.py test-provider --matches 5         # آزمون پوشش (روز ۱ هفتهٔ ۳)
  python run.py draft --fixture ID [--platform telegram] [--post-type preview]
  python run.py list-posts                        # پیش‌نویس‌های ذخیره‌شده
  python run.py show-post --post-id 1             # نمایش کامل یک پست
  python run.py export-post --post-id 1           # خروجی JSON مستقل (draft+fact)
  python run.py render-post --post-id 1           # رندر تصویر از پست آرشیوشده
  python run.py daily                             # زنجیرهٔ کامل روزانه (مرحلهٔ ۳ NEXT_STEPS)
  python run.py check-telegram                    # بررسی فقط-خواندنی توکن/کانال/ادمین (مرحلهٔ ۶)
  python run.py weekly-report                     # گزارش هفتگی کوتاه در docs/weekly/ (دروازهٔ ۳)
  python run.py daily --date 2026-11-19 --limit 4 # بازی‌های یک تاریخ مشخص، سقف پست
"""
from __future__ import annotations

import sys

# COMP-02: f-stringهای PEP 701 روی مفسر قدیمی SyntaxError می‌دهند؛ زودتر و روشن متوقف شو
if sys.version_info < (3, 12):
    sys.exit(f"XGPedia requires Python 3.12+ (found {sys.version_info[0]}.{sys.version_info[1]}).")

import argparse
import json
from datetime import UTC, datetime
from pathlib import Path

OK = "OK"
FAIL = "FAIL"

# سازگاری ویندوز: اگر خروجی به فایل/لاگ می‌رود UTF-8 باشد؛ کنسول تعاملی خودش یونیکد است
if sys.platform == "win32":
    for stream in (sys.stdout, sys.stderr):
        if not stream.isatty():
            try:
                stream.reconfigure(encoding="utf-8")
            except (AttributeError, OSError):
                pass

from src.xgpedia.config import CURRENT_SEASON_START
from src.xgpedia.db import init_db
from src.xgpedia.sync import data_freshness, season_label
from src.xgpedia.core.atomic_io import write_text_atomic

# anchor مسیر پروژه — دستورات همیشه از ریشهٔ پکیج کار می‌کنند، مستقل از cwd
ROOT = Path(__file__).resolve().parent


def _date_arg(s: str) -> str:
    """اعتبارسنجی --date برای دستور daily — خطای واضح اگر قالب YYYY-MM-DD نباشد."""
    datetime.strptime(s, "%Y-%m-%d")
    return s


def cmd_sync_results(args: argparse.Namespace) -> None:
    """دانلود CSV football-data.co.uk فصل داده‌شده → fixtures + statistics در DB."""
    from src.xgpedia.providers.football_data_couk import FootballDataCoUk
    from src.xgpedia.sync import prefetch_fixture_crests, sync_csv_results

    api = FootballDataCoUk()
    try:
        rows, payload_hash, path = api.fetch_season_rows(args.season)
        if not rows:
            print("No finished rows found - the CSV may contain only upcoming fixtures")
            return
        summary = sync_csv_results(rows, payload_hash, season_start=args.season)
        prefetch_fixture_crests()
        xg_rows = sum(1 for r in rows if r.home_xg is not None)
        print(f"Season {season_label(args.season)}: {len(rows)} finished matches")
        print(f"  xG available for {xg_rows}/{len(rows)} matches")
        print(f"  fixtures: {summary['fixtures_new']} new, {summary['fixtures_updated']} updated")
        print(f"  stat rows: {summary['stats_rows']}")
        print(f"  raw file: {path.name} - sha256 prefix: {payload_hash[:12]}")
    finally:
        api.close()


def cmd_fixtures(args: argparse.Namespace) -> None:
    """Workflow A — بازی‌های پیش‌رو از football-data.org."""
    from src.xgpedia.providers.football_data_org import FootballDataOrg
    from src.xgpedia.sync import prefetch_fixture_crests, sync_upcoming_fixtures

    try:
        api = FootballDataOrg()
    except Exception as e:  # noqa: BLE001 — توکن/شبکه؛ پیام واضح و خروج ۲
        print(f"Error: {e}")
        sys.exit(2)
    try:
        raw = api.upcoming_fixtures(days=args.days)
        summary = sync_upcoming_fixtures(raw)
        prefetch_fixture_crests()
        for m in raw.payload.get("matches", []):
            print(
                f"  {m['utcDate'][:16].replace('T', ' ')} UTC - "
                f"{m['homeTeam']['name']} vs {m['awayTeam']['name']}"
            )
        print(f"- {summary['total_in_payload']} upcoming matches, new: {summary['upcoming_new']}")
    finally:
        api.close()


def cmd_facts(args: argparse.Namespace) -> None:
    """ساخت JSON واقعیت‌ها برای یک fixture — ورودی لایهٔ تحریریه."""
    from src.xgpedia.sync import build_match_facts

    try:
        facts = build_match_facts(args.fixture, post_match=args.post_match)
    except ValueError as e:
        print(f"[FAIL] {e}")
        sys.exit(2)
    out = Path(args.out) if args.out else None
    text = json.dumps(facts, ensure_ascii=False, indent=2)
    if out:
        out.parent.mkdir(parents=True, exist_ok=True)
        write_text_atomic(out, text, encoding="utf-8")
        print(f"OK - saved to {out}")
    # پیش‌نمایش کنسول با ensure_ascii=True تا در هر ترمینالی درست دیده شود
    preview = json.dumps(facts, ensure_ascii=True, indent=2)
    print(preview[:1200])
    if len(preview) > 1200:
        print("... (use --out to save the full JSON)")


def cmd_status(_: argparse.Namespace) -> None:
    """تازگی داده — مبنای پایش cron روزانه."""
    info = data_freshness()
    print("Database status:")
    for k, v in info.items():
        print(f"  {k}: {v}")
    if info["last_finished_match"] != "-":
        last = info["last_finished_match"][:10]
        today = datetime.now(UTC).strftime("%Y-%m-%d")
        age = (datetime.strptime(today, "%Y-%m-%d") - datetime.strptime(last, "%Y-%m-%d")).days
        flag = "[WARN] data is stale (> 4 days)" if age > 4 else "[OK] fresh"
        print(f"  data age: {age} days - {flag}")


def cmd_test_provider(args: argparse.Namespace) -> None:
    """آزمون پوشش روی N مسابقهٔ اخیر CSV — خروجی docs/provider-test.md (فایل فارسی)."""
    from src.xgpedia.providers.football_data_couk import FootballDataCoUk

    api = FootballDataCoUk()
    try:
        rows, payload_hash, _ = api.fetch_season_rows(CURRENT_SEASON_START)
        sample = rows[-args.matches:]  # N بازی اخیر
        report = [
            "# آزمون پوشش football-data.co.uk",
            "",
            f"فصل: {season_label(CURRENT_SEASON_START)} · نمونه: {len(sample)} مسابقه · hash: {payload_hash[:12]}",
            "",
            "| مسابقه | xG | شوت | شوت در چارکوب | کرنر |",
            "|--------|----|------|----------------|------|",
        ]
        fields_ok = {"xg": 0, "shots": 0, "shots_on_target": 0, "corners": 0}
        for r in sample:
            has_xg = r.home_xg is not None and r.away_xg is not None
            has_shots = r.stats.get("total_shots") is not None
            has_sot = r.stats.get("shots_on_target") is not None
            has_corners = r.stats.get("corner_kicks") is not None
            fields_ok["xg"] += has_xg
            fields_ok["shots"] += has_shots
            fields_ok["shots_on_target"] += has_sot
            fields_ok["corners"] += has_corners
            report.append(
                f"| {r.date_utc} {r.home_team}-{r.away_team} "
                f"| {'+' if has_xg else 'x'} "
                f"| {'+' if has_shots else 'x'} "
                f"| {'+' if has_sot else 'x'} "
                f"| {'+' if has_corners else 'x'} |"
            )
        n = len(sample)
        report += [
            "",
            "## درصد پوشش",
            "",
            f"- xG: {fields_ok['xg']}/{n} ({fields_ok['xg'] / n:.0%})",
            f"- شوت: {fields_ok['shots']}/{n} ({fields_ok['shots'] / n:.0%})",
            f"- شوت در چارکوب: {fields_ok['shots_on_target']}/{n} ({fields_ok['shots_on_target'] / n:.0%})",
            f"- کرنر: {fields_ok['corners']}/{n} ({fields_ok['corners'] / n:.0%})",
            "",
            "منبع دوم: football-data.org — بازی‌های پیش‌رو و جدول (بدون xG، طبق طراحی سرویس).",
        ]
        out = ROOT / "docs" / "provider-test.md"
        out.parent.mkdir(exist_ok=True)
        write_text_atomic(out, "\n".join(report), encoding="utf-8")
        print(f"OK - report saved to {out}")
        print(
            f"coverage: xG {fields_ok['xg']}/{n}, shots {fields_ok['shots']}/{n}, "
            f"on-target {fields_ok['shots_on_target']}/{n}, corners {fields_ok['corners']}/{n}"
        )
    finally:
        api.close()


def cmd_list_fixtures(args: argparse.Namespace) -> None:
    """فهرست fixture_idهای ذخیره‌شده — برای انتخاب آرگومان دستور facts.

    جایگزین sqlite3 CLI که روی ویندوز به‌صورت پیش‌فرض نیست.
    """
    from src.xgpedia.db import db

    with db() as conn:
        rows = conn.execute(
            """
            SELECT fixture_id, kickoff_utc, home_team, away_team, status
            FROM fixtures
            ORDER BY kickoff_utc DESC, home_team
            LIMIT ?
            """,
            (args.limit,),
        ).fetchall()
    if not rows:
        print("No fixtures in DB yet - run first: python run.py sync-results")
        return
    for r in rows:
        mark = "F" if r["status"] == "finished" else "U"
        print(f"  [{mark}] {r['fixture_id']}  ({r['kickoff_utc']})")
    print(f"- {len(rows)} fixtures (F=finished, U=upcoming; raise the limit with --limit)")


def cmd_draft(args: argparse.Namespace) -> None:
    """تولید پیش‌نویس با LLM + عبور از هفت دروازهٔ validator + ذخیره در posts."""
    from src.xgpedia.editorial.draft import generate_draft, save_draft
    from src.xgpedia.editorial.llm_provider import OpenAICompatibleLLM
    from src.xgpedia.sync import build_match_facts

    try:
        llm = OpenAICompatibleLLM()
    except RuntimeError as e:
        print(f"Error: {e}")
        sys.exit(2)

    init_db()  # مهاجرت idempotent (ستون draft_json برای DBهای نسخهٔ قبل)
    facts = build_match_facts(args.fixture, post_match=(args.post_type == "post_match"))
    print(f"fixture: {facts['fixture_id']}")
    print(f"generating {args.post_type} for {args.platform} with {llm.model} ...")
    try:
        draft, _rep, n_attempts = generate_draft(
            llm, facts, post_type=args.post_type, target_platform=args.platform
        )
    except Exception as e:  # noqa: BLE001 — هر شکست LLM/دروازه: پیام کامل و خروج ۱
        print("[REJECTED] draft did not pass the 7 gates after 2 attempts")
        print(str(e)[:1500])
        sys.exit(1)

    post_id = save_draft(draft, facts=MatchFacts_from_dict(facts),
                         post_type=args.post_type, target_platform=args.platform)
    print(f"OK - post_id {post_id} (validated, attempt {n_attempts})")
    print(f"  title: {draft.title}")
    for b in draft.bullets:
        print(f"  - {b}")
    print(f"  caption: {draft.caption}")
    if draft.uncertainties:
        print(f"  uncertainties: {'; '.join(draft.uncertainties)}")
    print(f"  source_note: {draft.source_note}")
    print(f"  full JSON: python run.py show-post --post-id {post_id}")


def MatchFacts_from_dict(facts: dict):
    from src.xgpedia.normalization.models import MatchFacts

    return MatchFacts.model_validate(facts)


def cmd_list_posts(_: argparse.Namespace) -> None:
    """فهرست پست‌های ذخیره‌شده در posts — با وضعیت و نسخه."""
    from src.xgpedia.db import db

    with db() as conn:
        rows = conn.execute(
            """
            SELECT post_id, fixture_id, post_type, target_platform, content_version,
                   status, title, created_at
            FROM posts ORDER BY post_id DESC LIMIT 20
            """
        ).fetchall()
    if not rows:
        print("No posts yet - run: python run.py draft --fixture <id>")
        return
    for r in rows:
        print(
            f"  [{r['post_id']}] {r['status']:<10} v{r['content_version']} "
            f"{r['post_type']}/{r['target_platform']}  {r['title'] or '(no title)'}"
        )
        print(f"        fixture: {r['fixture_id']}  ({r['created_at']})")
    print(f"- {len(rows)} posts (latest 20)")


def cmd_show_post(args: argparse.Namespace) -> None:
    """نمایش کامل یک پست — draft_json + fact_json (ensure_ascii برای ترمینال)."""
    from src.xgpedia.db import db

    with db() as conn:
        r = conn.execute("SELECT * FROM posts WHERE post_id = ?", (args.post_id,)).fetchone()
    if r is None:
        print(f"No post with post_id {args.post_id} - run: python run.py list-posts")
        return
    print(f"post_id: {r['post_id']}")
    print(f"fixture: {r['fixture_id']}")
    print(f"type/platform: {r['post_type']} / {r['target_platform']}  v{r['content_version']}")
    print(f"status: {r['status']}   created: {r['created_at']}")
    print("draft_json:")
    print(r["draft_json"] or "(none)")
    print("fact_json:")
    print((r["fact_json"] or "")[:600] + ("..." if r["fact_json"] and len(r["fact_json"]) > 600 else ""))


def _load_post(post_id: int):
    """خواندن یک پست از DB → (row, draft_dict, facts_dict)؛ خطای واضح اگر نبود."""
    import json as _json

    from src.xgpedia.db import db

    with db() as conn:
        r = conn.execute("SELECT * FROM posts WHERE post_id = ?", (post_id,)).fetchone()
    if r is None:
        raise SystemExit(f"No post with post_id {post_id} - run: python run.py list-posts")
    if not r["draft_json"] or not r["fact_json"]:
        raise SystemExit(f"post {post_id} has no draft_json/fact_json - render needs a validated draft")
    return r, _json.loads(r["draft_json"]), _json.loads(r["fact_json"])


def cmd_export_post(args: argparse.Namespace) -> None:
    """خروجی JSON مستقل از یک پست — draft + fact + متادیتا در یک فایل for بردن/نگاه‌کردن."""
    import json as _json

    from src.xgpedia.config import ROOT

    r, draft, facts = _load_post(args.post_id)
    out = Path(args.out) if args.out else ROOT / "data" / "exports" / f"post_{args.post_id}_v{r['content_version']}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "post_id": r["post_id"],
        "fixture_id": r["fixture_id"],
        "post_type": r["post_type"],
        "target_platform": r["target_platform"],
        "content_version": r["content_version"],
        "status": r["status"],
        "created_at": r["created_at"],
        "draft": draft,
        "facts": facts,
    }
    write_text_atomic(out, _json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"OK - exported to {out}")
    print(f"  draft keys: {', '.join(draft.keys())}")
    print(f"  facts fixture: {facts.get('fixture_id', '?')}")


def cmd_render_post(args: argparse.Namespace) -> None:
    """رندر کارت تصویری از یک پست ذخیره‌شده — ورودی همان draft_json + fact_json آرشیوشده."""
    from src.xgpedia.config import ROOT
    from src.xgpedia.render.cards import render_preview_card

    r, draft, facts = _load_post(args.post_id)
    out_dir = Path(args.out) if args.out else ROOT / "output"
    try:
        html_path, img_path, cap_path = render_preview_card(
            draft,
            facts,
            out_dir=out_dir,
            post_id=r["post_id"],
            version=r["content_version"],
            platform=r["target_platform"],
            post_type=r["post_type"],
            layout=args.layout,
            fmt=args.format,
            brand_mono=args.mono,
        )
    except FileNotFoundError as e:
        print(f"[FAIL] {e}")
        sys.exit(2)
    print(f"OK - rendered post {r['post_id']} (v{r['content_version']} {r['post_type']}/{r['target_platform']})")
    print(f"  image:    {img_path}")
    print(f"  caption:  {cap_path}")
    print(f"  html:     {html_path}  (intermediate - font embedded, opens standalone)")


def cmd_publish(args: argparse.Namespace) -> None:
    """ارسال پست برای بازبینی/انتشار تلگرام (NEXT_STEPS مرحلهٔ ۲).

    --dry-run: کارت + کپشن فقط برای اولین ادمین می‌رود — چیزی منتشر نمی‌شود.
    بدون فلگ: پیام بازبینی با دکمهٔ تأیید/رد برای همهٔ ادمین‌ها؛ انتشار واقعی
    بعد از تأیید ادمین در ربات (python -m src.xgpedia.publishers.telegram_bot).
    """
    import asyncio

    from src.xgpedia.publishers.telegram_publish import publish_cli

    try:
        rc = asyncio.run(publish_cli(args.post_id, dry_run=args.dry_run))
    except SystemExit as e:  # پیام validate_env خودش [FAIL] دارد
        if isinstance(e.code, int):
            raise
        if str(e):
            print(str(e))
        sys.exit(2)
    except (ValueError, LookupError, FileNotFoundError) as e:
        print(f"[FAIL] {e}")
        sys.exit(2)
    sys.exit(rc)


def cmd_check_telegram(_: argparse.Namespace) -> None:
    """دروازهٔ ۳ — بررسی فقط-خواندنی پیکربندی تلگرام (NEXT_STEPS مرحلهٔ ۶).

    getMe/getChat/getChatMember — هیچ پیامی ارسال نمی‌شود؛ سه خطای رایج روز صفر
    (توکن غلط، رباتِ غیرادمینِ کانال، ادمینِ بدون /start) قبل از dry-run پیدا می‌شوند.
    """
    import asyncio

    from src.xgpedia import config
    from src.xgpedia.publishers.telegram_check import check_telegram, make_http_fetch

    async def _run() -> tuple[bool, list[str]]:
        fetch = make_http_fetch(config.TELEGRAM_BOT_TOKEN) if config.TELEGRAM_BOT_TOKEN else None
        return await check_telegram(
            fetch,
            token=config.TELEGRAM_BOT_TOKEN,
            channel_id=config.TELEGRAM_CHANNEL_ID,
            admin_ids=config.ADMIN_TELEGRAM_IDS,
        )

    ok, lines = asyncio.run(_run())
    print("Telegram readiness check (read-only, nothing is sent):")
    for line in lines:
        print(f"  {line}")
    if not ok:
        sys.exit(1)


def cmd_weekly_report(args: argparse.Namespace) -> None:
    """گزارش هفتگی کوتاه — معیار پایان دروازهٔ ۳ («گزارش هفتگی در docs/»).

    خلاصهٔ N روز آخر از DB: پست‌ها بر اساس وضعیت، انتشار ok/dry_run/خطا،
    تصمیم‌های ادمین‌ها، تازگی داده + رأیِ قاعدهٔ توقف (≥۲ خطای مهم).
    """
    from src.xgpedia.config import ROOT
    from src.xgpedia.reports import save_weekly_report

    init_db()
    path = save_weekly_report(ROOT, days=args.days)
    print(f"weekly report saved: {path}")
    print("open it in an editor (UTF-8) - Windows cmd cannot render Persian text")


def cmd_daily(args: argparse.Namespace) -> None:
    """زنجیرهٔ روزانهٔ سرتاسری (NEXT_STEPS مرحلهٔ ۳) — sync → status → پیش‌بازی فردا → صف تأیید.

    پیش‌فرض: بازی‌های فردای UTC که پستِ preview/telegram ندارند → facts → draft →
    render → صف تأیید تلگرام (اگر توکن هست). اجرای دوباره همان روز هیچ پست
    تکراری نمی‌سازد (idempotency روزانه). exit code: ۰ = کامل، ۱ = شکست جزئی.
    """
    from src.xgpedia.daily import run_daily

    init_db()  # مهاجرت idempotent — مثل cmd_draft
    if args.date:
        print(f"target date: {args.date}")
    else:
        print("target date: tomorrow (UTC)")
    res = run_daily(
        target_date=args.date,
        limit=args.limit,
        fmt=args.format,
        submit=not args.no_submit,
        sync=not args.no_sync,
    )
    if res.failed:
        print(f"[DONE-WITH-ERRORS] {len(res.failed)} fixture(s) failed - see messages above")
        sys.exit(res.exit_code)




def cmd_ig_auth(_args: argparse.Namespace) -> None:
    """ورود یک‌باره به اینستاگرام با instagrapi (بدون نیاز به Meta for Developers) و ذخیره session."""
    from src.xgpedia.publishers.omnichannel import run_interactive_ig_login

    run_interactive_ig_login()


def cmd_x_auth(_args: argparse.Namespace) -> None:
    """دریافت اولیهٔ Access Token و Refresh Token ایکس (OAuth 2.0 PKCE) و ذخیره در data/x_oauth_tokens.json."""
    from src.xgpedia.publishers.x_oauth import run_interactive_x_oauth_login

    run_interactive_x_oauth_login()


def cmd_test_platforms(_args: argparse.Namespace) -> None:
    """تست اتصال پلتفرم‌های انتشار همزمان (بله، ایتا، ایکس، اینستاگرام) بدون ارسال پست."""
    from src.xgpedia.publishers.omnichannel import verify_omnichannel_connections

    print("Checking Omnichannel publishing platforms from .env...")
    rows = verify_omnichannel_connections()
    for r in rows:
        if not r["configured"]:
            tag = "SKIP"
        else:
            tag = OK if r["ok"] else FAIL
        print(f"  [{tag}] {r['platform']:10s} -> {r['detail']}")


def cmd_bot(_args: argparse.Namespace) -> None:
    """اجرای ربات تلگرام ادمین + زمان‌بند خودکار پس‌زمینه."""
    import asyncio
    from src.xgpedia.publishers.telegram_bot import main as bot_main

    try:
        asyncio.run(bot_main())
    except KeyboardInterrupt:
        print("[bot] stopped cleanly by user (Ctrl+C)")


def cmd_today(args: argparse.Namespace) -> None:
    """گردش‌کار یک‌دستوری تعاملی برای بازی‌های شروع‌نشدهٔ امروز (همگام‌سازی → انتخاب → تولید → انتشار فوری/زمان‌بندی)."""
    import asyncio
    from src.xgpedia.config import ADMIN_TELEGRAM_IDS, TELEGRAM_BOT_TOKEN
    from src.xgpedia import today_workflow as tw

    if not args.no_sync:
        print("Step 1/2: syncing season stats + today unstarted fixtures...")
        report = tw.sync_today_matches()
        print(f"  [{OK if report.sync_results_ok else FAIL}] stats: {report.sync_results_detail}")
        print(f"  [{OK if report.sync_fixtures_ok else FAIL}] fixtures: {report.sync_fixtures_detail}")
        for err in report.errors:
            print(f"  [ERROR] {err}")
        matches = report.matches
    else:
        matches = tw.list_today_matches()

    while True:
        eligible = [m for m in matches if m.eligible]
        ineligible = [m for m in matches if not m.eligible]
        print(f"\n=== Today unstarted matches ({len(eligible)} eligible, {len(ineligible)} missing data) ===")
        for idx, m in enumerate(eligible, 1):
            st = ""
            if m.existing_post_status == "published":
                st = " [PUBLISHED]"
            elif m.scheduled_time:
                st = f" [SCHEDULED {m.scheduled_time}]"
            elif m.existing_post_id:
                st = f" [POST #{m.existing_post_id} {m.existing_post_status}]"
            print(f"  {idx}) {m.home_en} vs {m.away_en} | Tehran {m.kickoff_tehran} | {m.fixture_id}{st}")
        for m in ineligible:
            print(f"  -) [INELIGIBLE] {m.home_en} vs {m.away_en} ({m.kickoff_tehran}) -> {m.ineligible_reason}")

        if not eligible:
            print("No eligible unstarted matches found for today.")
            return

        choice = input("\nSelect match number (or 'r' refresh, 'q' quit): ").strip().lower()
        if choice in {"q", "quit", "exit"}:
            return
        if choice == "r":
            matches = tw.list_today_matches()
            continue
        if not choice.isdigit() or not (1 <= int(choice) <= len(eligible)):
            print("[WARN] invalid choice")
            continue

        picked = eligible[int(choice) - 1]
        print(f"Generating full post for {picked.home_en} vs {picked.away_en} ({picked.fixture_id})...")
        res = tw.generate_match_post(picked.fixture_id, fmt=args.format)
        if not res.ok:
            print(f"[FAIL] stage={res.failed_stage} | {res.error_title}")
            print(f"  detail: {res.error_detail}")
            continue

        print(f"OK - post #{res.post_id} v{res.content_version} generated:")
        print(f"  image:   {res.image_path}")
        print(f"  caption: {res.caption_path}")
        print(f"  html:    {res.html_path}")

        act = input("Action: [1] Publish now  [2] Schedule today (HH:MM)  [3] Back to list: ").strip()
        if act == "1":
            if not TELEGRAM_BOT_TOKEN or not ADMIN_TELEGRAM_IDS:
                print("[FAIL] TELEGRAM_BOT_TOKEN or ADMIN_TELEGRAM_IDS missing in .env")
                continue
            from aiogram import Bot
            from src.xgpedia.publishers import telegram_publish as tp
            from src.xgpedia.publishers.telegram_bot import make_transport

            async def _pub_now(_post_id: int = res.post_id):
                async with Bot(TELEGRAM_BOT_TOKEN) as bot:
                    return await tp.approve_and_publish(_post_id, min(ADMIN_TELEGRAM_IDS), make_transport(bot))

            try:
                out = asyncio.run(_pub_now())
                print(f"OK - published to channel (message_id={out['message_id']})")
            except Exception as e:
                print(f"[FAIL] publish error: {type(e).__name__}: {e}")
        elif act == "2":
            if not ADMIN_TELEGRAM_IDS:
                print("[FAIL] ADMIN_TELEGRAM_IDS missing in .env")
                continue
            hhmm = input("Enter today Tehran 24h time (e.g. 09:35 or 21:15): ").strip()
            try:
                s = tw.schedule_post_publish(res.post_id, hhmm, min(ADMIN_TELEGRAM_IDS))
                print(
                    f"OK - scheduled post #{res.post_id} for today {s['scheduled_time_tehran']} Tehran "
                    "(keep 'python run.py bot' running for automatic publish)"
                )
            except Exception as e:
                print(f"[FAIL] schedule error: {e}")

        matches = tw.list_today_matches()



def cmd_llm_status(_args: argparse.Namespace) -> None:
    """نمایش زنجیرهٔ فعال و اولویت‌بندی‌شدهٔ مدل‌های LLM و روترهای تصویر/ویدیو."""
    from src.xgpedia.editorial.llm_provider import build_free_llm_chain_from_env
    from src.xgpedia.media.free_media import FreeImageRouter, FreeVideoRouter

    chain = build_free_llm_chain_from_env()
    print(f"=== Active LLM Fallback Chain ({len(chain)} endpoints) ===")
    for i, ep in enumerate(chain, 1):
        auth = "API-KEY" if ep.api_key else ("NO-KEY" if not ep.require_auth else "MISSING-KEY")
        print(f"  {i:2d}) {ep.label:<42s} [{auth}] -> {ep.base_url}")
    print("\n=== Active Free Image Providers ===")
    print("  " + " -> ".join(FreeImageRouter().available_providers()))
    print("\n=== Active Free Video Providers ===")
    vp = FreeVideoRouter().available_providers()
    print("  " + (" -> ".join(vp) if vp else "none (set REPLICATE_API_TOKEN / HF_TOKEN or install ffmpeg)"))


def cmd_gen_image(args: argparse.Namespace) -> None:
    from src.xgpedia.media.free_media import generate_free_image

    res = generate_free_image(args.prompt, args.out, width=args.width, height=args.height)
    if res.ok:
        print(f"OK - image saved to {res.output_path} via {res.provider}")
    else:
        print("[FAIL] all free image providers failed:")
        for e in (res.errors or []):
            print(f"  - {e}")
        sys.exit(1)




def cmd_video_studio(args: argparse.Namespace) -> None:
    import asyncio
    from src.xgpedia.media.ai_video_providers import format_ai_video_status_fa
    from src.xgpedia.media.video_studio import (
        VIDEO_TEMPLATES,
        format_studio_catalog_text,
        render_studio_template_async,
    )

    if getattr(args, "ai_status", False):
        print(format_ai_video_status_fa().replace("<b>", "").replace("</b>", "").replace("<code>", "").replace("</code>", ""))
        return

    if getattr(args, "list", False) or (not getattr(args, "template", None) and not getattr(args, "render_all_demos", False)):
        print(format_studio_catalog_text())
        return

    if getattr(args, "render_all_demos", False):
        targets = [t.id for t in VIDEO_TEMPLATES]
    else:
        targets = [args.template]

    for tid in targets:
        out_p = args.out if (len(targets) == 1 and getattr(args, "out", None)) else None
        res = asyncio.run(
            render_studio_template_async(
                tid,
                output_mp4=out_p,
                music_style=getattr(args, "music", None),
                aspect=getattr(args, "aspect", None),
                engine=getattr(args, "engine", "auto"),
                narration_text=getattr(args, "narration", "") or "",
                use_live_data=bool(getattr(args, "live", False)),
                fps=int(getattr(args, "fps", 24) or 24),
            )
        )
        if res.ok and res.video_path:
            print(
                f"OK [{tid}] -> {res.video_path} "
                f"(engine={res.engine}, music={res.music_style}, aspect={res.aspect}, "
                f"dur={res.duration_sec:.1f}s, beats={res.beat_count}, drop={res.drop_time:.2f}s)"
            )
        else:
            print(f"[FAIL] [{tid}]: {res.error}")


def cmd_gen_video(args: argparse.Namespace) -> None:
    from src.xgpedia.media.free_media import generate_free_video

    res = generate_free_video(
        args.prompt or "",
        args.out,
        source_image=args.image,
        duration_sec=args.duration,
        width=args.width,
        height=args.height,
    )
    if res.ok:
        print(f"OK - video saved to {res.output_path} via {res.provider}")
    else:
        print("[FAIL] all free video providers failed:")
        for e in (res.errors or []):
            print(f"  - {e}")
        sys.exit(1)



def cmd_diagnose_modules(_args: argparse.Namespace) -> None:
    """تشخیص زندهٔ علت نبود دیتای ماژول‌های keyduel، signals و wave در DB و منابع رایگان."""
    from src.xgpedia.db import db, init_db
    init_db()
    with db() as conn:
        for tbl in ("fixture_odds", "team_enrichments", "team_metadata", "fixture_broadcasts"):
            try:
                cnt = conn.execute(f"SELECT COUNT(*) FROM {tbl}").fetchone()[0]
                print(f"DB table {tbl:<20s}: {cnt} rows")
            except Exception as e:
                print(f"DB table {tbl:<20s}: ERROR {e}")
        print("\nSample team_enrichments:")
        for r in conn.execute("SELECT team, season, provider, key_player_json IS NOT NULL AS has_kp, wave_json IS NOT NULL AS has_wave FROM team_enrichments LIMIT 10").fetchall():
            print(f"  {r['team']:<20s} | {r['season']} | {r['provider']:<18s} | kp={r['has_kp']} wave={r['has_wave']}")
        print("\nSample fixture_odds:")
        for r in conn.execute("SELECT home_team, away_team, match_date, home_odds, draw_odds, away_odds, provider FROM fixture_odds ORDER BY match_date DESC LIMIT 10").fetchall():
            print(f"  {r['match_date']} | {r['home_team']} vs {r['away_team']} | {r['home_odds']}/{r['draw_odds']}/{r['away_odds']} ({r['provider']})")


def cmd_init(_args: argparse.Namespace) -> None:
    init_db()
    print("OK - database created (data/dev.sqlite)")


def cmd_test_xg(args: argparse.Namespace) -> None:
    from src.xgpedia.providers.xg_engine import fetch_real_match_xg
    diag: list[str] = []
    res = fetch_real_match_xg(args.home, args.away, args.date, timeout=20.0, diag=diag)
    for line in diag:
        print("  •", line)
    if not res:
        print(f"❌ xG واقعی برای {args.home} vs {args.away} ({args.date}) پیدا نشد.")
    else:
        print(f"✅ منبع: {res.get('provider')} | {args.home} {res.get('home_xg')} - {res.get('away_xg')} {args.away}")
        if res.get("home_big_chances") is not None:
            print(f"   Big Chances: {res.get('home_big_chances')} - {res.get('away_big_chances')}")
        if res.get("home_shots"):
            print(f"   ShotMap: {len(res['home_shots'])} home shots, {len(res.get('away_shots') or [])} away shots | InsideBox: {res.get('home_inside_box')}-{res.get('away_inside_box')}")
        if res.get("momentum"):
            print(f"   Momentum: {len(res['momentum'])} buckets (5-min)")
        if res.get("top_players"):
            print(f"   Top Rated ({len(res['top_players'])}): " + ", ".join(f"{p['name']} ({p['rating']})" for p in res["top_players"][:3]))
        if res.get("motm"):
            print(f"   MOTM: {res['motm']['name']} ({res['motm']['rating']})")
        if res.get("home_gk") or res.get("away_gk"):
            print(f"   GKs: {(res.get('home_gk') or {}).get('name', '-')} vs {(res.get('away_gk') or {}).get('name', '-')}")


def cmd_visual_qa(args: argparse.Namespace) -> int | None:
    from src.xgpedia.render.visual_qa import run_visual_smoke_suite
    out_p = Path(args.out) if args.out else None
    results = run_visual_smoke_suite(out_p, include_instagram_jpeg=True)
    failed = 0
    for r in results:
        tag = OK if r.ok else FAIL
        print(
            f"  [{tag}] {r.card_name:18s} {r.fmt.upper():4s} "
            f"{r.actual_width}x{r.actual_height} ({r.file_bytes // 1024} KB) | "
            f"imgs={r.total_images} broken={len(r.broken_images)} clipped={len(r.clipped_texts)}"
        )
        for iss in r.issues:
            print(f"       ! {iss}")
        if not r.ok:
            failed += 1
    print(f"Visual QA summary: {len(results) - failed}/{len(results)} passed")
    return 1 if failed else 0


def cmd_correct_post(args: argparse.Namespace) -> None:
    from src.xgpedia.core.corrections import record_post_correction
    out_cp = record_post_correction(
        args.post_id, args.reason, admin_id=args.admin_id, old_value=args.old, new_value=args.new
    )
    print(f"OK - correction recorded for post #{out_cp['post_id']} at {out_cp['recorded_at']}")
    print(out_cp["notice_fa"])


def cmd_reconcile_publishes(args: argparse.Namespace) -> None:
    from src.xgpedia.publishers.telegram_publish import find_stale_publish_claims, reconcile_post_publish
    if args.post_id is not None and args.action:
        res_rc = reconcile_post_publish(
            args.post_id,
            action=args.action,
            telegram_message_id=args.message_id,
            admin_user_id=args.admin_id,
        )
        print(f"OK - post #{res_rc['post_id']} reconciled ({res_rc['action']}) -> status={res_rc['status']}")
    else:
        claims = find_stale_publish_claims(include_active=True)
        if not claims:
            print("OK - no pending publish_claims found.")
        else:
            for c in claims:
                flag = "STALE" if c["is_stale"] else "ACTIVE"
                print(f"[{flag}] post #{c['post_id']} ({c['post_status']}) age={c['age_sec']}s logged_mid={c['logged_message_id'] or '-'}")


def cmd_gate3_check(_args: argparse.Namespace) -> None:
    from src.xgpedia.core.alerting import format_gate3_report_ascii
    print(format_gate3_report_ascii())


def cmd_gallery(args: argparse.Namespace) -> None:
    import time as _time
    from src.xgpedia.publishers.gallery_server import start_gallery_server

    h = start_gallery_server(port=args.port, singleton=False)
    print(f"XGPedia Design Gallery ready at: {h.local_url}")
    print(f"For Telegram Mini App HTTPS tunnel: cloudflared tunnel --url http://127.0.0.1:{h.port}")
    print("Press Ctrl+C to stop...")
    try:
        while True:
            _time.sleep(1.0)
    except KeyboardInterrupt:
        h.stop()
        print("Gallery server stopped.")


def cmd_routines(args: argparse.Namespace) -> int | None:
    import re as _re_rt
    from src.xgpedia.core.routine_manager import (
        apply_routine_profile,
        format_routines_summary,
        set_calendar_mode,
    )
    from src.xgpedia.core.routine_runner import (
        evaluate_due_routines,
        execute_routine_slot,
        format_today_plan_text,
        set_engine_enabled,
    )

    if getattr(args, "profile", None):
        p_res = apply_routine_profile(args.profile)
        print(f"OK - routine profile switched to: {p_res['profile']} ({p_res['count']} routines)")
    if args.week_pattern or args.month_mode:
        set_calendar_mode(week_pattern=args.week_pattern, month_mode=args.month_mode)
    if args.engine:
        on_flag = args.engine == "on"
        set_engine_enabled(on_flag)
        print(f"OK - routine engine set to: {'ON' if on_flag else 'OFF'}")
    from src.xgpedia.core.endpoint_telemetry_hook import install_endpoint_telemetry_hook
    from src.xgpedia.core.redact import install_logging_redaction

    install_logging_redaction()
    install_endpoint_telemetry_hook()
    if getattr(args, "digest", False):
        from src.xgpedia.core.daily_ops_digest import build_daily_ops_digest, format_daily_ops_digest_html

        dig_clean = _re_rt.sub(r"<[^>]+>", "", format_daily_ops_digest_html(build_daily_ops_digest()))
        print(dig_clean)
    elif getattr(args, "events_check", False):
        from src.xgpedia.core.event_triggers import evaluate_event_triggers

        evs = evaluate_event_triggers()
        print(f"OK - detected {len(evs)} eligible EVENT:* trigger(s):")
        for ev in evs:
            print(f"  • [{ev['event_type']}] {ev['routine_id']} ({ev['card_type']}) -> {ev['target_label']}")
    elif getattr(args, "smoke_test", False) or getattr(args, "smoke_dry_run", False):
        import asyncio as _asyncio
        from src.xgpedia.core.capability_telemetry import export_capability_report_json
        from src.xgpedia.core.routine_smoke_suite import (
            export_smoke_report_json,
            format_smoke_report_text,
            run_routine_smoke_suite,
        )

        is_dry = bool(getattr(args, "smoke_dry_run", False))
        cards_arg = getattr(args, "cards", None)
        card_list = [c.strip() for c in str(cards_arg).split(",") if c.strip()] if cards_arg else None
        icons_sm = {"live_ok": "✅", "dry_ok": "✅", "fallback": "🟡", "failed": "❌"}

        def _on_card(idx: int, total: int, item: dict) -> None:
            ic = icons_sm.get(item["status"], "•")
            sec_i = item["elapsed_ms"] / 1000.0
            err_s = f" — {item['error'][:80]}" if item.get("error") else ""
            print(
                f"[{idx:02d}/{total:02d}] {ic} {item['card_type']} ({item['routine_id']}) "
                f"[{item['status']} · {sec_i:.1f}s]{err_s}",
                flush=True,
            )

        rep_sm = _asyncio.run(
            run_routine_smoke_suite(
                cards=card_list,
                dry_run=is_dry,
                sync_first=bool(getattr(args, "sync_first", False)),
                per_card_timeout_s=float(getattr(args, "timeout", 180.0)),
                on_card_done=_on_card,
            )
        )
        print("")
        print(format_smoke_report_text(rep_sm))
        out_sm = export_smoke_report_json(rep_sm)
        out_cap = export_capability_report_json()
        print(f"\nSaved smoke report -> {out_sm}")
        print(f"Updated capability report -> {out_cap}")
        return 0 if rep_sm["ok"] else 1
    elif args.run_now:
        out_rn = execute_routine_slot(
            args.run_now,
            target_ref="cli_manual",
            target_label="پیش‌نمایش متادیتای CLI",
            dry_run=True,
            record_run=False,
        )
        print(f"OK (dry-run, no PNG/publish, no run_key consumed) - {out_rn['routine_id']}: {out_rn['summary_fa']}")
    elif args.tick:
        due_now = evaluate_due_routines()
        print(f"OK (dry-run, no run_key consumed) - {len(due_now)} due routine(s) right now:")
        for d_item in due_now:
            print(f"  • {d_item['target_time']} | {d_item['routine_id']} ({d_item['card_type']} · {d_item['target_label']})")
        if due_now:
            print("Note: live PNG generation & Telegram delivery run inside `python run.py bot`.")
    elif args.plan_today:
        clean = _re_rt.sub(r"<[^>]+>", "", format_today_plan_text())
        print(clean)
    else:
        print(format_routines_summary(horizon=args.horizon))


def cmd_capability_report(args: argparse.Namespace) -> None:
    from src.xgpedia.core.capability_telemetry import (
        build_capability_report,
        export_capability_report_json,
        format_capability_report_text,
    )

    rep = build_capability_report()
    print(format_capability_report_text(rep, detail=bool(getattr(args, 'detail', False))))
    out_p = export_capability_report_json()
    print(f"\nSaved JSON report -> {out_p}")


def cmd_restore_drill(_args: argparse.Namespace) -> int | None:
    from src.xgpedia.db import run_restore_drill
    rep = run_restore_drill()
    status_tag = "OK" if rep["ok"] else "FAIL"
    print(f"{status_tag} - restore-drill integrity={rep['integrity_check']} schema=v{rep['schema_version']} backup={rep['backup_bytes']:,} B")
    print(f"  backup_path: {rep['backup_path']}")
    print(f"  tables: {len(rep['table_counts'])} (posts={rep['table_counts'].get('posts', 0)}, publishing_logs={rep['table_counts'].get('publishing_logs', 0)}, reel_outbox={rep['table_counts'].get('reel_outbox', 0)})")
    return 0 if rep["ok"] else 1


def cmd_send_alerts(args: argparse.Namespace) -> None:
    import asyncio as _asyncio
    from src.xgpedia.core.alerting import send_alert_digest_telegram
    out_al = _asyncio.run(send_alert_digest_telegram(dry_run=bool(args.dry_run)))
    if out_al.get("dry_run"):
        print(f"[DRY-RUN] target={out_al['chat_id']}")
        print(out_al["text"])
    else:
        print(f"OK - alert sent to {out_al['chat_id']} (attempts={out_al['attempts']})")


def cmd_data_chains(args: argparse.Namespace) -> None:
    from src.xgpedia.core.source_chain import format_chains_report_fa
    print(format_chains_report_fa(args.card))


def cmd_reset_beta_counter(_args: argparse.Namespace) -> None:
    from src.xgpedia.core.metrics_learner import reset_beta_counter
    n = reset_beta_counter()
    print(f"OK - beta-100 counter reset to 0/100 ({n} row(s) cleared from post_metrics)")


def cmd_data_quality_check(_args: argparse.Namespace) -> None:
    from src.xgpedia.core.data_quality_guard import find_finished_matches_missing_xg, format_data_quality_alert_fa
    miss = find_finished_matches_missing_xg()
    print(format_data_quality_alert_fa(miss).replace("<b>", "").replace("</b>", "").replace("<code>", "").replace("</code>", ""))


def cmd_sync_promoted_clubs(_args: argparse.Namespace) -> None:
    from src.xgpedia.core.promoted_clubs_sync import find_missing_clubs_in_standings, format_promoted_clubs_report_fa
    from src.xgpedia.providers.standings_free import fetch_live_standings
    items = fetch_live_standings() or []
    miss = find_missing_clubs_in_standings(items)
    print(format_promoted_clubs_report_fa(miss).replace("<b>", "").replace("</b>", "").replace("<code>", "").replace("</code>", ""))


def cmd_sync_uefa_xg(args: argparse.Namespace) -> None:
    from src.xgpedia.core.uefa_coverage import backfill_missing_uefa_xg, format_uefa_xg_backfill_report_fa
    rep = backfill_missing_uefa_xg(
        lookback_days=int(args.days),
        limit=int(args.limit),
        allow_playwright=bool(args.playwright),
        progress_cb=lambda msg: print(msg, flush=True),
    )
    print(format_uefa_xg_backfill_report_fa(rep).replace("<b>", "").replace("</b>", "").replace("<code>", "").replace("</code>", ""))


def cmd_publish_quarantine(args: argparse.Namespace) -> int:
    from src.xgpedia.db import init_db
    from src.xgpedia.publishers import receipts

    init_db()
    if not args.resolve:
        rows = receipts.list_quarantined()
        for row in rows:
            print(f"{row['channel']}  id={row['item_id']}  {row['state']}  {row['updated_at']}  {row['detail']}")
        print(f"quarantined: {len(rows)}")
        return 0
    if not (args.channel and args.item_id):
        print("--resolve needs --channel and --id")
        return 2
    if not any((r["channel"], r["item_id"]) == (args.channel, args.item_id) for r in receipts.list_quarantined()):
        print("no quarantined item with that channel and id")
        return 1
    if args.channel == "telegram":
        from src.xgpedia.publishers.telegram_publish import reconcile_post_publish

        action = "confirm_sent" if args.resolve == "sent" else "release_retry"
        reconcile_post_publish(int(args.item_id), action=action)
    else:
        receipts.resolve(args.channel, args.item_id, sent=args.resolve == "sent")
    print(f"resolved: {args.channel} {args.item_id} -> {args.resolve}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    """تعریف کامل CLI؛ `tools/gen_cli_reference.py` مرجع را از همین می‌سازد."""
    parser = argparse.ArgumentParser(
        prog="xgpedia",
        description="XGPedia data pipeline - v8 (numbers come from APIs, never from model memory)",
    )
    sub = parser.add_subparsers(dest="cmd", required=True)

    sub.add_parser("init", help="create the SQLite database")

    p_quar = sub.add_parser("publish-quarantine", help="list / resolve publishes with an unknown outcome")
    p_quar.add_argument("--resolve", choices=("sent", "retry"))
    p_quar.add_argument("--channel", choices=("telegram", "telegram_reel"))
    p_quar.add_argument("--id", dest="item_id")

    p_sync = sub.add_parser("sync-results", help="download results + xG CSV into DB")
    p_sync.add_argument("--season", type=int, default=CURRENT_SEASON_START,
                        help="season start year (e.g. 2026 = current 2026-27, 2025 = previous)")

    p_fix = sub.add_parser("fixtures", help="upcoming fixtures (needs football-data.org token)")
    p_fix.add_argument("--days", type=int, default=7)

    p_facts = sub.add_parser("facts", help="build the facts JSON for one fixture")
    p_facts.add_argument("--fixture", required=True)
    p_facts.add_argument("--out", default=None, help="optional output path for the JSON file")
    p_facts.add_argument("--post-match", action="store_true",
                         help="post-match facts: final score + this match's stats (finished matches only)")

    sub.add_parser("status", help="data freshness + DB stats")

    p_list = sub.add_parser("list-fixtures", help="list fixture IDs stored in DB (for facts)")
    p_list.add_argument("--limit", type=int, default=20)

    p_test = sub.add_parser("test-provider", help="provider field coverage test")
    p_test.add_argument("--matches", type=int, default=5)

    p_draft = sub.add_parser("draft", help="generate + validate a post draft with LLM")
    p_draft.add_argument("--fixture", required=True)
    p_draft.add_argument("--platform", default="telegram", choices=["telegram", "instagram", "website", "tiktok"])
    p_draft.add_argument("--post-type", default="preview", choices=["preview", "post_match", "number_of_day"])

    sub.add_parser("list-posts", help="list saved posts (drafts)")

    p_show = sub.add_parser("show-post", help="show one post in full")
    p_show.add_argument("--post-id", type=int, required=True)

    p_export = sub.add_parser("export-post", help="export one post as a standalone JSON file")
    p_export.add_argument("--post-id", type=int, required=True)
    p_export.add_argument("--out", default=None, help="output path (default: data/exports/post_<id>_v<ver>.json)")

    p_render = sub.add_parser("render-post", help="render a saved post to an image card (PNG/JPEG)")
    p_render.add_argument("--post-id", type=int, required=True)
    p_render.add_argument("--out", default=None, help="output directory (default: output/)")
    p_render.add_argument("--format", default="4:5", choices=["4:5", "9:16", "16:9"],
                          help="card format (default: 4:5 = 1080x1350; 9:16 = 1080x1920 story; 16:9 = 1920x1080 banner)")
    p_render.add_argument("--layout", default="smart", choices=["smart", "v1", "v2", "v3"],
                          help="module layout version (default: smart = data-driven selection)")
    p_render.add_argument("--mono", action="store_true",
                          help="monochrome white brand logo in the masthead (default: official duotone)")

    p_pub = sub.add_parser("publish", help="send a post to Telegram review/publish flow (aiogram)")
    p_pub.add_argument("--post-id", type=int, required=True)
    p_pub.add_argument("--dry-run", action="store_true",
                       help="send card + caption to the first admin only - nothing is published")

    sub.add_parser("check-telegram",
                   help="read-only Telegram config check (token/channel/admins - nothing is sent)")

    p_week = sub.add_parser("weekly-report", help="short weekly report into docs/weekly/ (Gate 3)")
    p_week.add_argument("--days", type=int, default=7,
                        help="report window in days (default 7)")

    p_daily = sub.add_parser(
        "daily", help="full daily chain: sync -> previews for target date -> review queue"
    )
    p_daily.add_argument("--date", type=_date_arg, default=None,
                         help="target date YYYY-MM-DD (default: tomorrow UTC)")
    p_daily.add_argument("--limit", type=int, default=8,
                         help="max posts per run - LLM cost cap (default 8)")
    p_daily.add_argument("--format", default="4:5", choices=["4:5", "9:16", "16:9"],
                         help="card format for renders (default 4:5 = telegram feed)")
    p_daily.add_argument("--no-submit", action="store_true",
                         help="render cards only - skip the Telegram review queue")
    p_daily.add_argument("--no-sync", action="store_true",
                         help="skip data sync and use DB as-is (testing / offline rerun)")

    p_today = sub.add_parser(
        "today",
        help="interactive 1-command workflow: sync today unstarted matches -> pick -> generate -> publish or schedule HH:MM",
    )
    p_today.add_argument("--no-sync", action="store_true", help="skip API/CSV sync and use DB as-is")
    p_today.add_argument("--format", default="4:5", choices=["4:5", "9:16", "16:9"], help="card format (default 4:5)")

    sub.add_parser("bot", help="run interactive Telegram admin bot + automatic publish scheduler")
    sub.add_parser("llm-status", help="show prioritized free LLM + image/video fallback chain")
    sub.add_parser("test-platforms", help="Test configured Omnichannel platforms (Bale, Eitaa, X, Instagram)")
    p_txg = sub.add_parser("test-xg", help="Test real Opta xG fetch (SofaScore / FotMob / Playwright / Understat)")
    p_txg.add_argument("home", help="Home team English name (e.g. Lille)")
    p_txg.add_argument("away", help="Away team English name (e.g. Bayern Munich)")
    p_txg.add_argument("date", help="Match date YYYY-MM-DD (e.g. 2026-11-25)")
    sp_vqa = sub.add_parser("visual-qa", help="آزمون رگرسیون بصری خودکار ۴ کارت کلیدی با Playwright (ابعاد/لوگو/سرریز متن)")
    sp_vqa.add_argument("--out", default=None, help="پوشه خروجی تصاویر QA (پیش‌فرض: output/visual_qa)")

    p_dc = sub.add_parser("data-chains", help="List all source-chain cards, required fields, and credibility-ranked data source chains")
    p_dc.add_argument("--card", default=None, help="Filter by card ID (e.g. post_match, pre_match, player_profile)")
    p_cp = sub.add_parser("correct-post", help="ثبت اصلاحیه رسمی برای پست منتشرشده در moderation_logs")
    p_cp.add_argument("post_id", type=int, help="شناسهٔ عددی پست")
    p_cp.add_argument("--reason", required=True, help="شرح علت اصلاحیه")
    p_cp.add_argument("--old", default=None, help="مقدار قبلی (اختیاری)")
    p_cp.add_argument("--new", default=None, help="مقدار اصلاح‌شده (اختیاری)")
    p_cp.add_argument("--admin-id", type=int, default=0, help="شناسهٔ ادمین ثبت‌کننده")
    p_rc = sub.add_parser("reconcile-publishes", help="بازبینی و تطبیق پست‌های گیرکرده در publish_claims پس از کرش (R02)")
    p_rc.add_argument("--post-id", type=int, default=None, help="شناسهٔ پست برای تطبیق")
    p_rc.add_argument("--action", choices=["confirm_sent", "release_retry"], default=None, help="اقدام تطبیق")
    p_rc.add_argument("--message-id", default="", help="شناسهٔ پیام کانال (مثلاً -100123:456)")
    p_rc.add_argument("--admin-id", type=int, default=0, help="شناسهٔ ادمین")
    sub.add_parser("gate3-check", help="بررسی آمادگی ۷ روزهٔ دروازهٔ ۳، توکن‌ها و کانال هشدار")
    sub.add_parser("restore-drill", help="تست خودکار بکاپ و بازیابی WAL دیتابیس در محیط ایزوله (R27)")
    sp_cap = sub.add_parser("capability-report", help="گزارش زنده تعداد و وضعیت واقعی ماژول‌ها، کپشن‌ها و اندپوینت‌ها")
    sp_cap.add_argument("--detail", action="store_true", help="نمایش تفکیک تک‌تک زیرماژول‌های هر ۲۶ کارت")
    sp_rt = sub.add_parser("routines", help="نمایش و مدیریت روتین‌های خودکارسازی (روزانه/هفتگی/ماهانه/رویدادمحور)")
    sp_rt.add_argument("--horizon", choices=["daily", "weekly", "monthly", "event"], default=None, help="فیلتر افق زمانی")
    sp_rt.add_argument("--week-pattern", choices=["standard_1m", "congested_2m", "league_plus_cup", "league_plus_euro"], default=None, help="تغییر الگوی هفته")
    sp_rt.add_argument("--month-mode", choices=["normal", "fifa_break", "off_season"], default=None, help="تغییر حالت ماه")
    sp_rt.add_argument("--profile", choices=["standard", "turbo_busy"], default=None, help="تغییر پروفایل روتین‌ها (استاندارد ۳۲تایی یا فوق‌فشرده ۵۰تایی)")
    sp_rt.add_argument("--plan-today", action="store_true", help="نمایش جدول زمانی زندهٔ اجرای امروز به وقت تهران")
    sp_rt.add_argument("--tick", action="store_true", help="نمایش dry-run روتین‌های در نوبت الان (بدون مصرف run_key)")
    sp_rt.add_argument("--events-check", action="store_true", help="پایش زندهٔ ۴ تریگر رویدادمحور EVENT:* (بدون ارسال)")
    sp_rt.add_argument("--digest", action="store_true", help="نمایش گزارش شبانهٔ عملیات روزانه (Daily Ops Digest)")
    sp_rt.add_argument("--run-now", default=None, help="اجرای فوری یک روتین مشخص با شناسه (مثلاً d_otd_history)")
    sp_rt.add_argument("--engine", choices=["on", "off"], default=None, help="روشن یا خاموش کردن موتور اجرای خودکار")
    sp_rt.add_argument("--smoke-test", action="store_true", help="اجرای آزمون زندهٔ دود (Smoke Test) روی هر ۲۶ خانوادهٔ کارت با تله‌متری")
    sp_rt.add_argument("--smoke-dry-run", action="store_true", help="اجرای سریع آفلاین Smoke Test روی ۲۶ کارت بدون شبکه و Playwright")
    sp_rt.add_argument("--cards", default=None, help="فیلتر کارت‌های مشخص با کاما برای Smoke Test (مثلاً standings,top_scorers,news)")
    sp_rt.add_argument("--timeout", type=float, default=180.0, help="حداکثر زمان مجاز هر کارت در Smoke Test بر حسب ثانیه (پیش‌فرض ۱۸۰)")
    sp_rt.add_argument("--sync-first", action="store_true", help="سینک سریع مسابقات امروز پیش از شروع Smoke Test زنده")
    sp_gal = sub.add_parser("gallery", help="راه‌اندازی سرور محلی گالری ۲۶کارته design_masters (آماده اتصال به Telegram Mini App)")
    sp_gal.add_argument("--port", type=int, default=8765, help="پورت سرور محلی (پیش‌فرض 8765)")
    p_al = sub.add_parser("send-alerts", help="ارسال گزارش هشدار/خطا به کانال هشدار تلگرام")
    p_al.add_argument("--dry-run", action="store_true", help="نمایش متن گزارش بدون ارسال به تلگرام")
    sub.add_parser("x-auth", help="X (Twitter) OAuth 2.0 PKCE one-time login & auto-refresh setup")
    sub.add_parser("ig-auth", help="Instagram direct login via instagrapi (no Meta Developer Portal needed)")
    sub.add_parser("diagnose-modules", help="inspect DB counts for keyduel, signals (+EV), wave, and coaches")

    p_img = sub.add_parser("gen-image", help="generate a high-quality free image using multi-provider fallback")
    p_img.add_argument("--prompt", required=True)
    p_img.add_argument("--out", default="output/generated_image.png")
    p_img.add_argument("--width", type=int, default=1080)
    p_img.add_argument("--height", type=int, default=1350)

    p_vid = sub.add_parser("gen-video", help="generate a high-quality free video or animated Reel from image")
    p_vid.add_argument("--prompt", default="")
    p_vid.add_argument("--image", default=None, help="optional source image/card PNG for local FFmpeg animated Reel")
    p_vid.add_argument("--out", default="output/generated_video.mp4")
    p_vid.add_argument("--duration", type=int, default=6)
    p_vid.add_argument("--width", type=int, default=1080)
    p_vid.add_argument("--height", type=int, default=1920)

    p_vs = sub.add_parser("video-studio", help="XGPedia Video Studio v2 (12 beat-synced templates + epic drums + AI video)")
    p_vs.add_argument("--list", action="store_true", help="list all 5 sections, 12 templates, and 4 epic drum styles")
    p_vs.add_argument("--ai-status", action="store_true", help="show configured free AI video & stock B-roll providers")
    p_vs.add_argument("--template", default=None, help="template ID to render (e.g. derby_beat_hype, top5_countdown_beat)")
    p_vs.add_argument("--render-all-demos", action="store_true", help="render demo MP4s for all 12 templates")
    p_vs.add_argument("--music", default=None, help="epic_taiko | stadium_war_drums | hype_phonk_drums | cinematic_climax")
    p_vs.add_argument("--aspect", default=None, help="9:16 | 4:5 | 16:9")
    p_vs.add_argument("--engine", default="auto", choices=["auto", "html", "native"], help="render engine")
    p_vs.add_argument("--narration", default="", help="optional Persian narration text via edge-tts")
    p_vs.add_argument("--fps", type=int, default=24)
    p_vs.add_argument("--live", action="store_true", help="feed live today data (matches/news/transfers/scorers) into the template")
    p_vs.add_argument("--out", default=None, help="optional output MP4 path")
    sub.add_parser("reset-beta-counter", help="reset post_metrics beta-100 approval counter to 0/100")
    sub.add_parser("data-quality-check", help="Data Quality Guard: detect finished matches missing xG after 1.5h")
    sub.add_parser("sync-promoted-clubs", help="Audit promoted/new clubs in live standings against the 4 symmetric config files")
    p_uefa = sub.add_parser("sync-uefa-xg", help="Backfill real xG for finished UEFA Europa/Champions League matches missing xG")
    p_uefa.add_argument("--days", type=int, default=14, help="Lookback window in days (default: 14)")
    p_uefa.add_argument("--limit", type=int, default=25, help="Max fixtures to backfill per run (default: 25)")
    p_uefa.add_argument("--playwright", action="store_true", help="Allow FotMob Playwright interception if HTTP fails")


    handlers = {
        "init": cmd_init,
        "sync-results": cmd_sync_results,
        "fixtures": cmd_fixtures,
        "facts": cmd_facts,
        "status": cmd_status,
        "list-fixtures": cmd_list_fixtures,
        "test-provider": cmd_test_provider,
        "draft": cmd_draft,
        "list-posts": cmd_list_posts,
        "show-post": cmd_show_post,
        "export-post": cmd_export_post,
        "render-post": cmd_render_post,
        "publish": cmd_publish,
        "check-telegram": cmd_check_telegram,
        "test-xg": cmd_test_xg,
        "visual-qa": cmd_visual_qa,
        "correct-post": cmd_correct_post,
        "reconcile-publishes": cmd_reconcile_publishes,
        "gate3-check": cmd_gate3_check,
        "gallery": cmd_gallery,
        "routines": cmd_routines,
        "capability-report": cmd_capability_report,
        "restore-drill": cmd_restore_drill,
        "send-alerts": cmd_send_alerts,
        "data-chains": cmd_data_chains,
        "test-platforms": cmd_test_platforms,
        "x-auth": cmd_x_auth,
        "ig-auth": cmd_ig_auth,
        "weekly-report": cmd_weekly_report,
        "daily": cmd_daily,
        "today": cmd_today,
        "bot": cmd_bot,
        "llm-status": cmd_llm_status,
        "diagnose-modules": cmd_diagnose_modules,
        "gen-image": cmd_gen_image,
        "gen-video": cmd_gen_video,
        "video-studio": cmd_video_studio,
        "reset-beta-counter": cmd_reset_beta_counter,
        "data-quality-check": cmd_data_quality_check,
        "sync-promoted-clubs": cmd_sync_promoted_clubs,
        "sync-uefa-xg": cmd_sync_uefa_xg,
        "publish-quarantine": cmd_publish_quarantine,
    }
    for name, handler in handlers.items():
        sub.choices[name].set_defaults(func=handler)
    return parser


def main(argv: list[str] | None = None) -> int:
    try:
        from src.xgpedia.core.redact import install_logging_redaction

        install_logging_redaction()
    except Exception:
        pass
    args = build_parser().parse_args(argv)
    result = args.func(args)
    return result if isinstance(result, int) else 0


if __name__ == "__main__":
    sys.exit(main())
