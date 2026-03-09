"""
Merge end-of-season rosters with keeper data and show keeper cost for every player.

Reference: 2025 keepers. The keeper file lists who was kept for the 2025 season:
  (round, years_prev) = round they were kept at for 2025, years with team before 2025.
After 2025, years = years_prev + 1. 2026 cost = one year of acceleration from (round, years).

Determines (round, years) for 2026 keeper cost using, in order:
1. 2025 keeper (same team) → round, years_prev + 1
2. trades_2025 (acquired by this team) → round from trade/draft, years = 1
3. draft_results_2025 (drafted/kept by this team in 2025) → round, years = 1
4. waiver_pickups_2025 (cut by other, picked up by this team) → same round/years as on previous team
5. If player was drafted in 2025 by any other team (cut, then picked up) → that draft round, year 1 (round preserved)
6. Else → FA (Round 16, Year 1)
"""

import csv
import re
import unicodedata
from pathlib import Path
from typing import Optional

from keeper_rules import (
    MIN_KEEPER_ROUND,
    ROOKIE_KEEPER_ROUND,
    MAX_KEEPER_YEARS_FA,
    MAX_KEEPER_YEARS_DRAFTED,
    next_keeper_round,
    years_remaining,
    is_grandfathered,
)

DATA_DIR = Path(__file__).resolve().parent / "data"
# Prefer 2025 keepers (reference season); fall back to keepers_2024 if only that exists
KEEPERS_2025_CSV = DATA_DIR / "keepers_2025.csv"
KEEPERS_2024_CSV = DATA_DIR / "keepers_2024.csv"
DRAFT_CSV = DATA_DIR / "draft_results_2025.csv"
TRADES_CSV = DATA_DIR / "trades_2025.csv"
WAIVER_PICKUPS_CSV = DATA_DIR / "waiver_pickups_2025.csv"
ROOKIES_CSV = DATA_DIR / "rookies_2026.csv"
STATS_RANKS_CSV = DATA_DIR / "player_stats_ranks.csv"

# Team renames: roster name -> keeper file name (for matching 2025 keepers)
TEAM_ALIASES = {"Bim Bohm": "James Woods", "Feld of Dreams": "Feld Of Dreams", "Hoo Lee Shit": "Hoo Lee SHit", "Elly De La Crew": "Hello Soto", "Skenes Jeans & Skubal Snacks": "Dreams & EnDEVERS", "Acuna Matata": "Acuna", "Maybe Next Year": "Metzger", "Launching Pad": "Clase Closed"}

# (keeper_team, roster_player_name) -> keeper player key (for initials/nicknames/typos)
ROSTER_PLAYER_TO_KEEPER: dict[tuple[str, str], str] = {
    ("Hello Soto", "Elly De La Cruz"): "EDLC",
    ("Acuna", "Julio Rodríguez"): "J Rodriquez",  # keeper file has typo Rodriquez
    ("Jared F's Fine Team", "Shohei Ohtani (Batter)"): "S Ohtani (H)",
}


def _fold_accent(s: str) -> str:
    """Lowercase and fold accents for matching (e.g. Díaz -> diaz)."""
    n = unicodedata.normalize("NFKD", s.lower())
    return "".join(c for c in n if not unicodedata.combining(c))


def _normalize_last_name(full_name: str) -> str:
    """e.g. 'Bobby Witt Jr.' -> 'witt', 'Edwin Díaz' -> 'diaz'."""
    name = full_name.strip()
    for suffix in (" Jr.", " Jr", " III", " II", " IV", " Sr."):
        if name.endswith(suffix):
            name = name[: -len(suffix)].strip()
            break
    parts = name.split()
    last = (parts[-1] if parts else name).lower()
    return _fold_accent(last)


def _keeper_last_name(keeper_name: str) -> str:
    """e.g. 'B Witt' -> 'witt', 'E Diaz' -> 'diaz' (normalized for match)."""
    parts = keeper_name.strip().split()
    last = parts[-1] if parts else keeper_name
    return _fold_accent(last.lower())


def _normalize_name_for_lookup(full_name: str) -> str:
    """Normalize for draft/trade lookup: fold accents, lowercase, strip parentheticals."""
    s = re.sub(r"\s*\([^)]*\)\s*", " ", full_name).strip()  # e.g. "Shohei Ohtani (Batter)" -> "Shohei Ohtani"
    return _fold_accent(s.lower())


def load_keepers(path: Optional[Path] = None) -> list:
    """Load keeper list. Prefer keepers_2025.csv (2025 keepers); else keepers_2024.csv."""
    path = path or (KEEPERS_2025_CSV if KEEPERS_2025_CSV.exists() else KEEPERS_2024_CSV)
    rows = []
    with open(path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            row["round"] = int(row["round"])
            row["years_prev"] = int(row["years_prev"])
            row["is_fa"] = row.get("is_fa", "").strip().lower() == "true"
            row["_last"] = _keeper_last_name(row["player"])
            rows.append(row)
    return rows


def load_eos_rosters() -> list[dict]:
    """Load all data/eos_roster_*.csv files into one list."""
    out = []
    for path in sorted(DATA_DIR.glob("eos_roster_*.csv")):
        with open(path, newline="", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                out.append(row)
    return out


def load_draft_2025_lookup() -> dict[tuple[str, str], int]:
    """(team, normalized_player_name) -> round drafted/kept in 2025."""
    lookup: dict[tuple[str, str], int] = {}
    if not DRAFT_CSV.exists():
        return lookup
    with open(DRAFT_CSV, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            team = row["team"].strip()
            player = row["player"].strip()
            rnd = int(row["round"])
            key = (team, _normalize_name_for_lookup(player))
            lookup[key] = rnd
    return lookup


def load_draft_round_by_player_2025() -> dict[str, int]:
    """
    normalized_player_name -> round (from 2025 draft, any team).
    Used when a player was cut: they keep their draft round on the new team.
    """
    out: dict[str, int] = {}
    if not DRAFT_CSV.exists():
        return out
    with open(DRAFT_CSV, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            player = row["player"].strip()
            if not player:
                continue
            norm = _normalize_name_for_lookup(player)
            rnd = int(row["round"])
            # Keep earliest (best) round if same player drafted twice (shouldn't happen)
            if norm not in out or rnd < out[norm]:
                out[norm] = rnd
    return out


def load_trades_2025_lookup(
    draft_lookup: dict[tuple[str, str], int],
) -> dict[tuple[str, str], str]:
    """(to_team, normalized_player_name) -> from_team. Trade does not change keeper status; we use previous owner's (round, years)."""
    lookup: dict[tuple[str, str], str] = {}
    if not TRADES_CSV.exists():
        return lookup
    with open(TRADES_CSV, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            player = row["player"].strip()
            if player == "draft_pick":
                continue
            to_team = row["to_team"].strip()
            from_team = row["from_team"].strip()
            key = (to_team, _normalize_name_for_lookup(player))
            lookup[key] = from_team
    return lookup


def load_player_stats_ranks() -> dict:
    """
    Load optional player stats and Yahoo ranks.
    Returns dict: normalized_player_name -> { rank_2025_eos, rank_2026_preseaon, R, HR, RBI, SB, AVG, W, SV, K, ERA, WHIP, ... }
    """
    out = {}
    if not STATS_RANKS_CSV.exists():
        return out
    with open(STATS_RANKS_CSV, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            player = row.get("player", "").strip()
            if not player:
                continue
            key = _normalize_name_for_lookup(player)
            out[key] = {k.strip(): v.strip() if isinstance(v, str) else v for k, v in row.items() if k}
    return out


def load_rookies_lookup() -> set:
    """
    Set of normalized player names who are MLB rookie-eligible (by AB/IP thresholds).
    Those players can be kept up to Round 25 instead of being capped at 16.
    """
    out = set()
    if not ROOKIES_CSV.exists():
        return out
    with open(ROOKIES_CSV, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            player = row.get("player", "").strip()
            if player:
                out.add(_normalize_name_for_lookup(player))
    return out


def load_waiver_pickups_lookup() -> dict[tuple[str, str], str]:
    """
    (to_team, normalized_player_name) -> from_team (team that cut them).
    If a player was cut by Team A and picked up as FA by Team B, keeper status is unchanged:
    Team B gets the same (round, years) the player had on Team A.
    """
    lookup: dict[tuple[str, str], str] = {}
    if not WAIVER_PICKUPS_CSV.exists():
        return lookup
    with open(WAIVER_PICKUPS_CSV, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            player = row.get("player", "").strip()
            if not player:
                continue
            from_team = row.get("from_team", "").strip()  # team that cut them
            to_team = row.get("to_team", "").strip()  # team that picked them up
            if not from_team or not to_team:
                continue
            key = (to_team, _normalize_name_for_lookup(player))
            lookup[key] = from_team
    return lookup


def _keeper_team(roster_team: str) -> str:
    """Resolve roster team name to keeper-file team name (for renames)."""
    return TEAM_ALIASES.get(roster_team, roster_team)


def match_roster_to_keeper(roster_player: str, team: str, keepers: list) -> Optional[dict]:
    """Return keeper row if this roster player was a keeper on this team."""
    lookup_team = _keeper_team(team)
    # Check explicit roster->keeper mapping (e.g. Elly De La Cruz -> EDLC)
    key = (lookup_team, roster_player)
    if key in ROSTER_PLAYER_TO_KEEPER:
        keeper_key = ROSTER_PLAYER_TO_KEEPER[key]
        for k in keepers:
            if k["team"] == lookup_team and k["player"] == keeper_key:
                return k
        return None
    last = _normalize_last_name(roster_player)
    for k in keepers:
        if k["team"] != lookup_team:
            continue
        if k["_last"] == last:
            return k
    return None


def get_keeper_state_for_team(
    player: str,
    team: str,
    keepers: list[dict],
    draft_lookup: dict[tuple[str, str], int],
) -> tuple[int, int, bool]:
    """
    Get (round, years, is_fa) for this player on this team using 2025 keepers and 2025 draft.
    No trade logic - used to get the state a player had on a team (e.g. before they were traded).
    """
    lookup_team = _keeper_team(team)
    norm = _normalize_name_for_lookup(player)
    k = match_roster_to_keeper(player, team, keepers)
    if k:
        return (k["round"], k["years_prev"] + 1, k["is_fa"])
    draft_key = (team, norm)
    if draft_key in draft_lookup:
        return (draft_lookup[draft_key], 1, False)
    return (16, 1, True)  # FA


def roster_with_keeper_costs() -> list[dict]:
    keepers = load_keepers()
    roster = load_eos_rosters()
    draft_lookup = load_draft_2025_lookup()
    draft_round_by_player = load_draft_round_by_player_2025()
    trades_lookup = load_trades_2025_lookup(draft_lookup)
    waiver_lookup = load_waiver_pickups_lookup()
    rookies = load_rookies_lookup()
    stats_ranks = load_player_stats_ranks()
    out = []
    for r in roster:
        team = r["team"]
        player = r["player"]
        pos = r.get("position_group", "")
        norm = _normalize_name_for_lookup(player)
        lookup_team = _keeper_team(team)

        rnd, yr, is_fa, source = None, None, None, None

        # 1) 2025 keeper (same team): file has (round, years_prev) for 2025 → years through 2025 = years_prev + 1
        k = match_roster_to_keeper(player, team, keepers)
        if k:
            rnd = k["round"]
            yr = k["years_prev"] + 1  # years through 2025 (2025 was one more season)
            is_fa = k["is_fa"]
            source = "keeper"

        # 2) Acquired via trade → keeper status unchanged (same round, years as on previous team)
        if rnd is None:
            trade_key = (team, norm)
            if trade_key in trades_lookup:
                from_team = trades_lookup[trade_key]
                rnd, yr, is_fa = get_keeper_state_for_team(
                    player, from_team, keepers, draft_lookup
                )
                source = "trade"

        # 3) Drafted/kept in 2025 by this team
        if rnd is None:
            draft_key = (team, norm)
            if draft_key in draft_lookup:
                rnd = draft_lookup[draft_key]
                yr = 1
                is_fa = False
                source = "draft"

        # 4) Cut by another team, then picked up as FA by this team → keeper status unchanged
        if rnd is None:
            waiver_key = (team, norm)
            if waiver_key in waiver_lookup:
                from_team = waiver_lookup[waiver_key]
                rnd, yr, is_fa = get_keeper_state_for_team(
                    player, from_team, keepers, draft_lookup
                )
                source = "waiver (cut by other)"

        # 5) Cut/dropped by another team (no waiver row): draft round still follows the player
        if rnd is None and norm in draft_round_by_player:
            rnd = draft_round_by_player[norm]
            yr = 1
            is_fa = False
            source = "waiver (dropped, round preserved)"

        # 6) FA / in-season add (true free agent)
        if rnd is None:
            rnd, yr, is_fa = 16, 1, True
            source = "FA (in-season)"

        # New system: min keeper round 16; MLB rookie-eligible can be kept up to Round 25
        # Use actual (round, years) for acceleration; cap only the *output* cost, not the input round.
        is_rookie = norm in rookies
        max_round = ROOKIE_KEEPER_ROUND if is_rookie else MIN_KEEPER_ROUND

        # Cost for *upcoming* season:
        # - True FAs (in-season adds): first keeper year = Round 16 (or Round 25 if rookie-eligible).
        # - Dropped then picked up: pretend the drop didn't happen — use (round, years) and apply normal acceleration (e.g. R2 yr1 → R1).
        # - Kept/drafted/traded/waiver: apply one year of acceleration.
        if source == "FA (in-season)":
            cost_upcoming = max_round if is_rookie else rnd  # Rookie FA = 25, else 16
        else:
            # Grandfathered players who are already past max years in the old system
            # should still move up one more time: clamp years at the max when
            # computing the next round so they don't get "stuck" at the same round.
            max_years = MAX_KEEPER_YEARS_FA if is_fa else MAX_KEEPER_YEARS_DRAFTED
            years_for_round = min(yr, max_years) if yr is not None else 0
            cost_upcoming = next_keeper_round(rnd, years_for_round, is_free_agent=is_fa)
        cost_upcoming = min(cost_upcoming, max_round) if cost_upcoming else None
        # Next year's cost (season after that)
        next_r = next_keeper_round(cost_upcoming or rnd, yr + 1, is_free_agent=is_fa) if cost_upcoming else 0
        if next_r:
            next_r = min(next_r, max_round)

        rem = years_remaining(yr, is_free_agent=is_fa)
        grandfathered = is_grandfathered(yr, is_free_agent=is_fa)
        can_keep = rem > 0
        extra = stats_ranks.get(norm, {})
        rank_2025_eos = extra.get("rank_2025_eos", "")
        rank_2026_preseaon = extra.get("rank_2026_preseaon", "")
        out.append({
            "team": team,
            "player": player,
            "position_group": pos,
            "keeper_round": cost_upcoming or rnd,
            "keeper_years": yr,
            "next_round": next_r if next_r else None,
            "years_remaining": rem,
            "can_keep": can_keep,
            "grandfathered": grandfathered,
            "source": source,
            "rank_2025_eos": rank_2025_eos,
            "rank_2026_preseaon": rank_2026_preseaon,
            "stats_extra": extra,
        })
    return out


def format_player_stats(p: dict) -> str:
    """Format stats line for display: hitters R/HR/RBI/SB/AVG, pitchers W/SV/K/ERA/WHIP."""
    e = p.get("stats_extra") or {}
    pos = (p.get("position_group") or "").strip().upper()
    if pos == "P":
        w, sv, k, era, whip = e.get("W"), e.get("SV"), e.get("K"), e.get("ERA"), e.get("WHIP")
        parts = [x for x in (w, sv, k, era, whip) if x]
        return " · ".join(parts) if parts else "—"
    r, hr, rbi, sb, avg = e.get("R"), e.get("HR"), e.get("RBI"), e.get("SB"), e.get("AVG")
    parts = [x for x in (r, hr, rbi, sb, avg) if x]
    return " · ".join(parts) if parts else "—"


def print_roster_costs(rows: Optional[list] = None) -> None:
    rows = rows or roster_with_keeper_costs()
    by_team: dict[str, list[dict]] = {}
    for r in rows:
        by_team.setdefault(r["team"], []).append(r)

    for team in sorted(by_team.keys()):
        players = by_team[team]
        print(f"\n{team}")
        print("-" * 70)
        for p in players:
            rem = p["years_remaining"]
            if not p["can_keep"]:
                status = "CANNOT KEEP"
            elif p.get("grandfathered"):
                status = f"R{p['next_round']}  (final year)"
            else:
                nr = p["next_round"]
                status = f"R{nr}  (yr left: {rem})"
            src = p["source"]
            pos = f"  [{p['position_group']}]" if p.get("position_group") else ""
            print(f"  {p['player']:<24}  {status:<24}  {src}{pos}")
        print()


if __name__ == "__main__":
    rows = roster_with_keeper_costs()
    print("End-of-season roster → 2026 keeper cost (new system)")
    print_roster_costs(rows)
