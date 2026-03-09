"""
Load last year's keepers from CSV and show 2025 keeper cost under the new rules.

Assumes each player's current round and years_prev carry into the new system.
By default treats all as drafted (4-year max). Add is_fa column to CSV to mark FAs (5-year max).
"""

import csv
from pathlib import Path
from typing import Optional

from keeper_rules import next_keeper_round, years_remaining, is_grandfathered

DATA_DIR = Path(__file__).resolve().parent / "data"
KEEPERS_CSV = DATA_DIR / "keepers_2024.csv"


def load_keepers(path: Optional[Path] = None) -> list:
    path = path or KEEPERS_CSV
    rows = []
    with open(path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            row["round"] = int(row["round"])
            row["years_prev"] = int(row["years_prev"])
            # Optional: row.get("is_fa","").lower() == "true" when you add that column
            row["is_fa"] = row.get("is_fa", "").strip().lower() == "true"
            rows.append(row)
    return rows


def apply_new_rules(keepers: list[dict]) -> list[dict]:
    out = []
    for k in keepers:
        rnd = k["round"]
        yr = k["years_prev"]
        is_fa = k["is_fa"]
        next_r = next_keeper_round(rnd, yr, is_free_agent=is_fa)
        rem = years_remaining(yr, is_free_agent=is_fa)
        grandfathered = is_grandfathered(yr, is_free_agent=is_fa)
        # Grandfathered players get one final year at current round
        out.append({
            **k,
            "next_round": next_r if next_r else None,
            "years_remaining": rem,
            "can_keep": rem > 0,
            "grandfathered": grandfathered,
        })
    return out


def print_by_team(keepers: list[dict]) -> None:
    by_team: dict[str, list[dict]] = {}
    for k in keepers:
        t = k["team"]
        by_team.setdefault(t, []).append(k)

    for team in sorted(by_team.keys()):
        players = by_team[team]
        print(f"\n{team}")
        print("-" * 60)
        for p in players:
            rem = p["years_remaining"]
            nr = p["next_round"]
            if not p["can_keep"]:
                status = "CANNOT KEEP"
            elif p.get("grandfathered"):
                status = f"R{nr} (final year)"
            else:
                status = f"R{nr} (yr left: {rem})"
            print(f"  {p['player']:<22}  RD{p['round']}  yr{p['years_prev']}  →  {status}")
        print()


if __name__ == "__main__":
    keepers = load_keepers()
    keepers = apply_new_rules(keepers)
    print("2024 keepers → 2025 keeper cost (new system, all treated as drafted)")
    print_by_team(keepers)
