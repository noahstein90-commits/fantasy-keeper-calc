"""
Export roster + keeper costs to a CSV you can import into Google Sheets.

Run: python export_for_sheets.py

Creates: data/keeper_export_for_sheets.csv

Then in Google Sheets: File → Import → Upload → select the CSV.
"""

import csv
from pathlib import Path

from roster_keepers import roster_with_keeper_costs, format_player_stats

DATA_DIR = Path(__file__).resolve().parent / "data"
OUTPUT_CSV = DATA_DIR / "keeper_export_for_sheets.csv"


def _section(p: dict) -> str:
    pos = (p.get("position_group") or "").strip().upper()
    return "Pitchers" if pos == "P" else "Hitters"


def _status(p: dict) -> str:
    if not p["can_keep"]:
        return "Cannot keep"
    if p.get("grandfathered"):
        return "Final year"
    return f"Yr left: {p['years_remaining']}"


def main() -> None:
    rows = roster_with_keeper_costs()
    for p in rows:
        p["_section"] = _section(p)
        p["_status"] = _status(p)
        p["_stats"] = format_player_stats(p)

    # Sort: by team, then Hitters then Pitchers, then round, then player
    rows.sort(key=lambda x: (
        x["team"],
        0 if x["_section"] == "Hitters" else 1,
        x["keeper_round"],
        x["player"],
    ))

    fieldnames = [
        "Team",
        "Section",
        "Player",
        "Position",
        "Keeper Round",
        "Years Remaining",
        "Status",
        "Can Keep",
        "Source",
    ]
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    with open(OUTPUT_CSV, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames, extrasaction="ignore")
        w.writeheader()
        for p in rows:
            w.writerow({
                "Team": p["team"],
                "Section": p["_section"],
                "Player": p["player"],
                "Position": p.get("position_group", ""),
                "Keeper Round": p["keeper_round"],
                "Years Remaining": p["years_remaining"],
                "Status": p["_status"],
                "Can Keep": "Yes" if p["can_keep"] else "No",
                "Source": p.get("source", ""),
            })

    print(f"Wrote {OUTPUT_CSV}")
    print("In Google Sheets: File → Import → Upload → select this CSV.")


if __name__ == "__main__":
    main()
