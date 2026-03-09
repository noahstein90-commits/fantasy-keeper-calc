# Fantasy Baseball Keeper Value Tool

Helps your league evaluate **keeper cost** under your rules so you can compare cost vs. projected value.

## Keeper Rules (encoded in `keeper_rules.py`)

| Rule | Value |
|------|--------|
| **Min keeper round** | 16 (free agents / late picks start here) |
| **All players (drafted or FA)** | Max **5 keeper seasons**, then return to draft |
| **Free agents** | Max **5 keeper seasons** (Years 1–5 at 16→11→7→3→1) |
| **Rounds 1–3** | Can only be kept in Round 1 (no lower) |
| **After 3 years with team** | Acceleration increases by +1 round per year |
| **Grandfathered** | Players already at max get **one final season**; they move up rounds per the new system for that year, then return to draft (e.g. Witt RD 15, yr 4 → R10 final year). |
| **Cut then FA pickup** | If Team A cuts a player and Team B picks them up as a free agent, keeper status is **unchanged** (Team B gets the same round/years as Team A had). Record in `data/waiver_pickups_2025.csv`. |
| **MLB rookie-eligible** | Players still under MLB rookie thresholds (AB/IP) can be kept up to **Round 25**. List them in `data/rookies_2026.csv` (one column: `player`). Everyone else caps at Round 16. |

**Annual round increase (before the +1 after year 3):**

- **Round 16+** → move up 5 rounds per year  
- **Rounds 11–15** → move up 4 rounds per year  
- **Rounds 7–10** → move up 3 rounds per year  
- **Rounds 4–6** → move up 2 rounds per year  
- **Rounds 1–3** → stay in Round 1  

## Web app (managers + commissioner)

A simple website lets **managers** see their roster with keeper cost and **submit their keepers**, and the **commissioner** can view everyone’s selections.

**Run the app:**

```bash
cd fantasy-keeper-calc
pip install -r requirements.txt
flask --app app run
```

Then open **http://127.0.0.1:5000** in your browser.

### Deploy so others can use it from the internet (Render)

**First time? No accounts yet?** Use the exact click-by-click guide: **[DEPLOY_STEPS.md](DEPLOY_STEPS.md)**.

To give your league a public URL (e.g. `https://fantasy-keeper-calc.onrender.com`):

1. **Push the project to GitHub** (if you haven’t already). Make sure the `data/` folder (rosters, draft, keepers, etc.) is committed so the deployed app has your league data.

2. **Sign up at [Render](https://render.com)** (free account).

3. **New → Web Service**, connect your GitHub repo, and select the `fantasy-keeper-calc` repository.

4. **Settings:**  
   - **Build command:** `pip install -r requirements.txt`  
   - **Start command:** `gunicorn app:app --bind 0.0.0.0:$PORT`  
   (If you use the repo’s `Procfile` or `render.yaml`, Render may fill these in.)

5. Click **Create Web Service**. After the first deploy, Render will show a URL like `https://fantasy-keeper-calc-xxxx.onrender.com`. Share that with your league.

**Note:** On Render’s free tier, the app may spin down after inactivity; the first visit after a while can take 30–60 seconds. Keeper selections are stored in `data/keeper_selections_2026.json`; on free tier this file can be reset on redeploys. For a long-running league, consider adding a [Render persistent disk](https://render.com/docs/disks) mounted at `data` so selections survive restarts.

- **Home:** Choose your team → see your full roster with cost (round) and status (years left / final year / cannot keep). Check the players you want to keep and click **Save my keepers**.
- **Commissioner:** Click “Commissioner: view all keeper selections” to see each team’s submitted keepers. Selections are stored in `data/keeper_selections_2026.json`.

No login: managers pick their team by name. For a private league you can run this on your own machine or deploy it (e.g. a small cloud host) and share the URL.

## Export to Google Sheets

To get the same roster + keeper data into a spreadsheet:

```bash
cd fantasy-keeper-calc
python3 export_for_sheets.py
```

This writes **`data/keeper_export_for_sheets.csv`** with columns: Team, Section (Hitters/Pitchers), Player, Position, Keeper Round, Years Remaining, Status, Can Keep, Source.

**In Google Sheets:** File → Import → Upload → select `keeper_export_for_sheets.csv`. Choose “Replace spreadsheet” or “Insert new sheet(s)” and finish the import. You can filter by Team or Section, or use it as a backup/view of the app data.

## Quick use (command line)

```bash
cd fantasy-keeper-calc
python3 calculator.py
```

This prints the full keeper schedule for:
- Free agent (starts Round 16)
- Player drafted in Round 10
- Player drafted in Round 5  

Plus a one-off summary for “Round 7, 2 years kept.”

## Using the rules in code

```python
from keeper_rules import (
    next_keeper_round,
    years_remaining,
    keeper_schedule,
    MIN_KEEPER_ROUND,
)

# Next year’s keeper round (0 = cannot keep)
# Use is_free_agent=True for FA pickups; False for drafted players
next_round = next_keeper_round(7, 2, is_free_agent=False)  # → 4

# Years left before they must return to draft
remaining = years_remaining(2, is_free_agent=False)  # → 2 (drafted: 4 total)

# Full schedule: 5 years for drafted or FA
schedule = keeper_schedule(10, is_free_agent=False)
# [(1, 10), (2, 7), (3, 4), (4, 1), (5, 1)]  — Year 6 cannot be kept
schedule_fa = keeper_schedule(16, is_free_agent=True)
# [(1, 16), (2, 11), (3, 7), (4, 3), (5, 1)]
```

```python
from calculator import summarize_player, print_schedule

# One player summary (is_free_agent=False for drafted, True for FA)
info = summarize_player(11, 1, name="Juan Soto", is_free_agent=False)
# → next_keeper_round, years_remaining, can_keep, etc.

# Print full schedule for a round or FA
print_schedule(16, is_free_agent=True)
print_schedule(10, is_free_agent=False)
```

## Last year's keepers

- **`data/keepers_2024.csv`** – All 2024 keepers: `team`, `player`, `round`, `years_prev` (years in previous system).
- **`load_keepers.py`** – Loads the CSV and applies the new rules so you see each player’s **2025 keeper round** and **years remaining**.

```bash
python3 load_keepers.py
```

Output is grouped by team: player, current RD/yr, then → next round or "CANNOT KEEP". Everyone is treated as **drafted** (4-year max) unless you add an `is_fa` column to the CSV with `true` for free-agent keepers (5-year max).

## End-of-season rosters → keeper cost

- **`data/eos_roster_<TeamName>.csv`** – One CSV per team with columns: `team`, `player`, `position_group` (B or P). Paste from Yahoo and we’ll add the file (or you add rows).
- **`roster_keepers.py`** – Loads all `eos_roster_*.csv` files, matches players to `keepers_2024` by last name, and treats anyone not in last year’s keepers as an in-season add (FA = Round 16, Year 1). Prints each player’s 2025 keeper round and years remaining.

```bash
python3 roster_keepers.py
```

After you send each team’s roster, we add a `data/eos_roster_<TeamName>.csv`; once all are in, the script shows every team’s roster with keeper cost in one run.

## Draft results

- **`data/draft_results_2025.csv`** – Last year's draft: `round`, `pick`, `player`, `team` (canonical team names). Use this to see where each player was drafted or kept (keeper cost round). Team names match the roster files (e.g. NoMans Team, Bim Bohm, Bartolo 4 President, Skenes Jeans & Skubal Snacks).

- **`data/trades_2025.csv`** – In-season trades: `date`, `player`, `round` (keeper/draft round if known), `from_team`, `to_team`. Use this to see who was acquired via trade; keeper round usually stays with the player. Blank `round` = not specified in the trade log (can be filled from draft/keeper data).

## Next steps (value layer)

Once you add:

- **League size** (e.g. 12 teams) and **roster size** (e.g. 23)  
- **Projections** (e.g. Steamer/ATC) or **draft values** (e.g. auction $ or round-based value)  

we can add:

- **Value over replacement** (or value over round) by position  
- **Keeper value** = projected value − cost of the keeper round (or $ cost)  
- **Multi-year value** (e.g. NPV of keeping for remaining years vs. re-drafting)  

Share those inputs when you’re ready and we’ll wire them into this calculator.
