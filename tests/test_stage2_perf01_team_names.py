"""PERF-01: `canonical_team_name` با حافظه و ایندکس، دقیقاً همان خروجی اسکن خطی."""
from __future__ import annotations

from src.xgpedia import config as cfg

_PREFIXES = ("afc ", "fc ", "fk ", "sk ", "sc ", "ac ", "as ", "rc ", "rcd ", "cd ", "ud ", "ca ", "sv ",
             "vfb ", "vfl ", "ssc ", "us ", "ogc ", "club ")
_SUFFIXES = (" & hove albion fc", " & hove albion", " hotspur fc", " hotspur", " afc", " fc", " fk", " cf",
             " sk", " sc", " kv", " 1909", " 1893", " 1846")


def _reference(raw_name: str, fdo_id: int | None = None) -> str:
    """الگوریتم پیش از PERF-01 (فقط اسکن خطی، بدون هیچ ایندکس)."""
    if not raw_name:
        return raw_name
    cleaned = raw_name.strip()
    low, fold = cleaned.lower(), cfg._ascii_fold(cleaned)
    m = cfg.load_team_mapping()
    all_teams = {**m.get("relegated_2025_26", {}), **m.get("teams", {})}

    def cands(canonical: str, info: dict) -> list[str]:
        return [canonical, str(info.get("csv_short", "") or ""), *[str(a or "") for a in info.get("aliases") or []]]

    for key, transform in ((low, str.lower), (fold, cfg._ascii_fold)):
        for canonical, info in all_teams.items():
            if any(c.strip() and transform(c.strip()) == key for c in cands(canonical, info)):
                return canonical

    norm = fold
    for prefix in _PREFIXES:
        if norm.startswith(prefix):
            norm = norm[len(prefix):].strip()
    for suffix in _SUFFIXES:
        if norm.endswith(suffix):
            norm = norm[: -len(suffix)].strip()
    for canonical, info in all_teams.items():
        if any(cfg._ascii_fold(c) == norm for c in cands(canonical, info)):
            return canonical
    for suffix in (" united", " city", " town", " albion", " wanderers"):
        if norm.endswith(suffix):
            cand = norm[: -len(suffix)].strip()
            for canonical in all_teams:
                if cfg._ascii_fold(canonical) == cand:
                    return canonical
    if fdo_id is not None:
        matches = [c for c, info in all_teams.items() if info.get("fdo_id") == fdo_id]
        if len(matches) == 1:
            return matches[0]
    return cleaned


def _corpus() -> list[tuple[str, int | None]]:
    m = cfg.load_team_mapping()
    out: list[tuple[str, int | None]] = []
    for group in ("teams", "relegated_2025_26"):
        for canonical, info in m.get(group, {}).items():
            forms = [canonical, canonical.upper(), f"  {canonical.lower()}  ", f"{canonical} FC",
                     f"FC {canonical}", f"{canonical} United", cfg._ascii_fold(canonical),
                     str(info.get("csv_short") or ""), *(info.get("aliases") or [])]
            out += [(f, None) for f in forms]
            out.append(("Unknown Side", info.get("fdo_id")))
    out += [("", None), ("   ", None), ("FC", None), ("پرسپولیس", None), ("Sporting Nowhere FC", None)]
    return out


def test_identical_to_linear_scan_on_full_corpus() -> None:
    corpus = _corpus()
    assert len(corpus) >= 1000
    diff = [(n, i) for n, i in corpus if cfg.canonical_team_name(n, i) != _reference(n, i)]
    assert not diff, diff[:10]
    # بار دوم از حافظه
    assert all(cfg.canonical_team_name(n, i) == _reference(n, i) for n, i in corpus[:200])


def test_reloaded_mapping_is_picked_up_and_collisions_keep_first_wins(monkeypatch) -> None:
    first = {"teams": {"Alpha FC": {"csv_short": "Alpha", "aliases": ["Málaga X"]},
                       "Beta FC": {"csv_short": "Beta", "aliases": ["Malaga X"]}}}
    monkeypatch.setattr(cfg, "load_team_mapping", lambda: first)
    assert cfg.canonical_team_name("malaga x") == "Beta FC"  # تطبیق دقیق پیش از تطبیق بدون اعراب
    assert cfg.canonical_team_name("MALAGA X FC") == "Alpha FC"  # fold: اولین تیم برنده است
    second = {"teams": {"Gamma FC": {"csv_short": "Alpha", "aliases": []}}}
    monkeypatch.setattr(cfg, "load_team_mapping", lambda: second)
    assert cfg.canonical_team_name("Alpha") == "Gamma FC"


def test_repeated_lookup_does_not_refold(monkeypatch) -> None:
    name = "Totally Unknown Club For Memo"
    cfg.canonical_team_name(name)
    calls: list[str] = []
    real = cfg._ascii_fold
    monkeypatch.setattr(cfg, "_ascii_fold", lambda t: calls.append(t) or real(t))
    assert cfg.canonical_team_name(name) == name
    assert calls == []


def test_dead_names_are_gone() -> None:
    assert not hasattr(cfg, "canonical_from_csv")
    assert not hasattr(cfg, "DISPLAY_TZ")
