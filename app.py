"""
Simple web app: managers see keeper options and submit choices; commissioner sees all selections.
Run: flask --app app run
Then open http://127.0.0.1:5000
"""

import json
import re
from pathlib import Path
from typing import Optional

from flask import Flask, redirect, render_template_string, request, url_for

# Import after we're in project directory
from roster_keepers import roster_with_keeper_costs, format_player_stats

app = Flask(__name__)
DATA_DIR = Path(__file__).resolve().parent / "data"
SELECTIONS_FILE = DATA_DIR / "keeper_selections_2026.json"


def team_to_slug(name: str) -> str:
    """e.g. 'Bim Bohm' -> 'bim-bohm', 'G The Return' -> 'g-the-return'."""
    s = re.sub(r"[^\w\s-]", "", name.lower())
    s = re.sub(r"[-\s]+", "-", s).strip("-")
    return s or "team"


def slug_to_team(slug: str, all_teams: list) -> Optional[str]:
    """Resolve slug back to exact team name."""
    slug = slug.lower()
    for t in all_teams:
        if team_to_slug(t) == slug:
            return t
    return None


def load_selections() -> dict[str, list[str]]:
    """{ team_name: [player1, player2, ...] }"""
    if not SELECTIONS_FILE.exists():
        return {}
    with open(SELECTIONS_FILE, encoding="utf-8") as f:
        return json.load(f)


def save_selections(selections: dict[str, list[str]]) -> None:
    SELECTIONS_FILE.parent.mkdir(parents=True, exist_ok=True)
    with open(SELECTIONS_FILE, "w", encoding="utf-8") as f:
        json.dump(selections, f, indent=2)


def get_roster_by_team() -> dict[str, dict]:
    """Return { team: { "hitters": [...], "pitchers": [...] } }, each sorted by keeper_round, player."""
    rows = roster_with_keeper_costs()
    by_team: dict[str, list[dict]] = {}
    for r in rows:
        t = r["team"]
        by_team.setdefault(t, []).append(r)
    result: dict[str, dict] = {}
    for t in by_team:
        all_players = by_team[t]
        hitters = [p for p in all_players if (p.get("position_group") or "").strip().upper() != "P"]
        pitchers = [p for p in all_players if (p.get("position_group") or "").strip().upper() == "P"]
        for p in hitters + pitchers:
            p["stats_display"] = format_player_stats(p)
        hitters.sort(key=lambda x: (x["keeper_round"], x["player"]))
        pitchers.sort(key=lambda x: (x["keeper_round"], x["player"]))
        result[t] = {"hitters": hitters, "pitchers": pitchers}
    return result


# One-time load of roster data (could cache or reload on request)
_ROSTER_BY_TEAM: Optional[dict] = None


def roster_by_team() -> dict[str, list[dict]]:
    global _ROSTER_BY_TEAM
    if _ROSTER_BY_TEAM is None:
        _ROSTER_BY_TEAM = get_roster_by_team()
    return _ROSTER_BY_TEAM


# ---------- Templates (inline for simplicity) ----------
# MLB-style theme: navy, red, white
YAHOO_LEAGUE_URL = "https://baseball.fantasysports.yahoo.com/b1/47666"

HOME_HTML = """
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Keeper Selection</title>
  <link href="https://fonts.googleapis.com/css2?family=Oswald:wght@500;600;700&family=Source+Sans+3:wght@400;600;700&display=swap" rel="stylesheet">
  <style>
    * { box-sizing: border-box; }
    :root {
      --mlb-navy: #0C2340;
      --mlb-navy-light: #1a3a5c;
      --mlb-red: #BF0D3E;
      --mlb-red-light: #d4144a;
      --mlb-white: #FFFFFF;
      --mlb-off: #F5F5F0;
      --mlb-gold: #C4A35A;
    }
    body { font-family: 'Source Sans 3', system-ui, sans-serif; max-width: 720px; margin: 0 auto; padding: 0; background: var(--mlb-off); color: var(--mlb-navy); min-height: 100vh; }
    .hero { background: linear-gradient(135deg, var(--mlb-navy) 0%, var(--mlb-navy-light) 100%); color: white; padding: 28px 24px 32px; text-align: center; border-bottom: 4px solid var(--mlb-red); }
    .hero h1 { font-family: 'Oswald', sans-serif; font-size: 2rem; font-weight: 700; margin: 0 0 6px 0; letter-spacing: 0.05em; text-transform: uppercase; }
    .hero .tagline { font-size: 0.95rem; opacity: 0.9; margin: 0; }
    .hero .diamond { display: inline-block; width: 12px; height: 12px; background: var(--mlb-red); transform: rotate(45deg); margin: 0 8px; vertical-align: middle; }
    .main { padding: 24px; }
    .nav-links { margin-bottom: 24px; }
    .league-link { display: inline-block; padding: 12px 20px; background: var(--mlb-red); color: white; border-radius: 6px; font-weight: 700; font-family: 'Oswald', sans-serif; font-size: 1rem; letter-spacing: 0.03em; text-transform: uppercase; }
    .league-link:hover { background: var(--mlb-red-light); color: white; text-decoration: none; }
    h2 { font-family: 'Oswald', sans-serif; font-size: 1.25rem; color: var(--mlb-navy); margin: 0 0 12px 0; letter-spacing: 0.03em; }
    .main > p { margin: 0 0 20px 0; color: #444; }
    .team-list { list-style: none; padding: 0; margin: 0; }
    .team-list li { margin: 0 0 10px 0; }
    .team-list a { display: block; padding: 16px 20px; background: var(--mlb-white); border-left: 4px solid var(--mlb-red); border-radius: 4px; text-decoration: none; color: var(--mlb-navy); font-weight: 600; box-shadow: 0 2px 4px rgba(12,35,64,0.08); transition: transform 0.15s, box-shadow 0.15s; }
    .team-list a:hover { transform: translateX(4px); box-shadow: 0 4px 12px rgba(12,35,64,0.12); border-left-color: var(--mlb-navy); }
    .commissioner-link { margin-top: 28px; padding-top: 20px; border-top: 2px dashed rgba(12,35,64,0.2); }
    .commissioner-link a { color: var(--mlb-red); font-weight: 600; }
    .commissioner-link a:hover { color: var(--mlb-red-light); }
    .rules { background: var(--mlb-white); border: 2px solid #e0e0dc; border-radius: 6px; padding: 20px 24px; margin-top: 24px; font-size: 0.9rem; line-height: 1.65; color: #444; box-shadow: 0 2px 8px rgba(0,0,0,0.06); }
    .rules h2 { margin-top: 0; }
    .rules ul { margin: 0.5rem 0 0 1.25rem; padding: 0; }
    .rules li { margin: 0.4rem 0; }
  </style>
</head>
<body>
  <header class="hero">
    <h1>Keeper selection</h1>
    <p class="tagline">2026 draft</p>
  </header>
  <div class="main">
    <div class="nav-links">
      <a href="{{ yahoo_league_url }}" target="_blank" rel="noopener" class="league-link">Yahoo League →</a>
    </div>
    <h2>Select your team</h2>
    <p>Choose your team to see keeper options and submit your keepers.</p>
    <ul class="team-list">
      {% for team in teams %}
      <li><a href="{{ url_for('manager', team_slug=team_slugs[team]) }}">{{ team }}</a></li>
      {% endfor %}
    </ul>
    <p class="commissioner-link"><a href="{{ url_for('commissioner') }}">Commissioner: view all keeper selections</a></p>
    <section class="rules" aria-label="Keeper rules">
      <h2>Keeper rules</h2>
      <ul>
        <li><strong>Min keeper round:</strong> 16 (FA / late picks start at 16).</li>
        <li><strong>All players:</strong> max 5 keeper seasons, then return to draft.</li>
        <li><strong>Free agents:</strong> max 5 keeper seasons, then return to draft.</li>
        <li><strong>Grandfathered:</strong> players already at max get one final season; they move up rounds per the rules for that year, then return to draft.</li>
        <li><strong>Rounds 1–3:</strong> can only be kept in Round 1 (no lower).</li>
        <li><strong>After 3 years with team:</strong> acceleration increases by 1 round per year.</li>
        <li><strong>Cut then FA pickup:</strong> if Team A cuts a player and Team B picks them up as a FA, keeper status is unchanged (Team B gets same round/years as Team A had).</li>
        <li><strong>MLB rookie-eligible</strong> (by AB/IP): can be kept up to Round 25 (see rookies_2026.csv).</li>
      </ul>
    </section>
  </div>
</body>
</html>
"""

MANAGER_HTML = """
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Keepers – {{ team }}</title>
  <link href="https://fonts.googleapis.com/css2?family=Oswald:wght@500;600;700&family=Source+Sans+3:wght@400;600;700&display=swap" rel="stylesheet">
  <style>
    * { box-sizing: border-box; }
    :root { --mlb-navy: #0C2340; --mlb-navy-light: #1a3a5c; --mlb-red: #BF0D3E; --mlb-red-light: #d4144a; --mlb-white: #FFFFFF; --mlb-off: #F5F5F0; }
    body { font-family: 'Source Sans 3', system-ui, sans-serif; max-width: 1100px; margin: 0 auto; padding: 0; background: var(--mlb-off); color: var(--mlb-navy); min-height: 100vh; }
    .hero { background: linear-gradient(135deg, var(--mlb-navy) 0%, var(--mlb-navy-light) 100%); color: white; padding: 20px 24px; border-bottom: 4px solid var(--mlb-red); }
    .hero h1 { font-family: 'Oswald', sans-serif; font-size: 1.75rem; font-weight: 700; margin: 0; letter-spacing: 0.04em; }
    .nav { padding: 14px 24px; background: var(--mlb-white); border-bottom: 2px solid #e8e8e8; font-size: 0.95rem; }
    .nav a { color: var(--mlb-navy); font-weight: 600; margin-right: 16px; }
    .nav a:hover { color: var(--mlb-red); }
    .nav .league-link { padding: 6px 14px; background: var(--mlb-red); color: white; border-radius: 4px; }
    .nav .league-link:hover { background: var(--mlb-red-light); color: white; }
    .main { padding: 24px; }
    .main > p { margin: 0 0 20px 0; color: #444; }
    table { width: 100%; border-collapse: collapse; margin: 16px 0; background: var(--mlb-white); border-radius: 6px; overflow: hidden; box-shadow: 0 2px 8px rgba(12,35,64,0.08); }
    th, td { padding: 12px 14px; text-align: left; border-bottom: 1px solid #eee; }
    th { background: var(--mlb-navy); color: white; font-family: 'Oswald', sans-serif; font-weight: 600; font-size: 0.9rem; letter-spacing: 0.03em; }
    .cost { font-weight: 700; color: var(--mlb-red); }
    .cannot { color: #999; }
    .final-year { color: #b8860b; }
    button { padding: 12px 24px; background: var(--mlb-red); color: white; border: none; border-radius: 6px; font-size: 1rem; cursor: pointer; font-family: 'Oswald', sans-serif; font-weight: 600; letter-spacing: 0.03em; text-transform: uppercase; }
    button:hover { background: var(--mlb-red-light); }
    .msg { margin-top: 16px; padding: 12px; border-radius: 8px; }
    .msg.success { background: #d1e7dd; color: #155724; }
    .msg.error { background: #f8d7da; color: #721c24; }
    .count { margin: 12px 0; color: #555; font-weight: 600; }
    .section-title { margin: 28px 0 10px 0; font-family: 'Oswald', sans-serif; font-size: 1.2rem; color: var(--mlb-navy); font-weight: 600; letter-spacing: 0.03em; }
  </style>
</head>
<body>
  <header class="hero"><h1>{{ team }}</h1></header>
  <div class="nav"><a href="{{ url_for('home') }}">← All teams</a> <a href="{{ yahoo_league_url }}" target="_blank" rel="noopener" class="league-link">Yahoo League</a></div>
  <div class="main">
  <p>Check the players you want to keep. Cost is the round you’ll use for 2026.</p>
  <form method="post" action="{{ url_for('manager', team_slug=team_slug) }}">
    <div class="section-title">Hitters</div>
    <table>
      <thead>
        <tr>
          <th>Keep</th>
          <th>Player</th>
          <th>Pos</th>
          <th>Cost</th>
          <th>Status</th>
        </tr>
      </thead>
      <tbody>
        {% for p in hitters %}
        <tr class="{{ 'cannot' if not p.can_keep else '' }}">
          <td>{% if p.can_keep %}<input type="checkbox" name="keeper" value="{{ p.player }}" {{ 'checked' if p.player in selected else '' }}>{% else %}—{% endif %}</td>
          <td>{{ p.player }}</td>
          <td>{{ p.position_group }}</td>
          <td class="cost">R{{ p.keeper_round }}</td>
          <td>{% if p.grandfathered %}<span class="final-year">Final year</span>{% elif p.can_keep %}yr left: {{ p.years_remaining }}{% else %}Cannot keep{% endif %}</td>
        </tr>
        {% endfor %}
      </tbody>
    </table>
    <div class="section-title">Pitchers</div>
    <table>
      <thead>
        <tr>
          <th>Keep</th>
          <th>Player</th>
          <th>Pos</th>
          <th>Cost</th>
          <th>Status</th>
        </tr>
      </thead>
      <tbody>
        {% for p in pitchers %}
        <tr class="{{ 'cannot' if not p.can_keep else '' }}">
          <td>{% if p.can_keep %}<input type="checkbox" name="keeper" value="{{ p.player }}" {{ 'checked' if p.player in selected else '' }}>{% else %}—{% endif %}</td>
          <td>{{ p.player }}</td>
          <td>{{ p.position_group }}</td>
          <td class="cost">R{{ p.keeper_round }}</td>
          <td>{% if p.grandfathered %}<span class="final-year">Final year</span>{% elif p.can_keep %}yr left: {{ p.years_remaining }}{% else %}Cannot keep{% endif %}</td>
        </tr>
        {% endfor %}
      </tbody>
    </table>
    <p class="count">Selected: <strong id="count">0</strong> keepers</p>
    <button type="submit">Save my keepers</button>
  </form>
  {% if msg %}
  <div class="msg {{ msg_type }}">{{ msg }}</div>
  {% endif %}
  </div>
  <script>
    const form = document.querySelector('form');
    const countEl = document.getElementById('count');
    function updateCount() {
      countEl.textContent = form.querySelectorAll('input[name=keeper]:checked').length;
    }
    form.querySelectorAll('input[name=keeper]').forEach(cb => cb.addEventListener('change', updateCount));
    updateCount();
  </script>
</body>
</html>
"""

COMMISSIONER_HTML = """
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Commissioner – Keeper selections</title>
  <link href="https://fonts.googleapis.com/css2?family=Oswald:wght@500;600;700&family=Source+Sans+3:wght@400;600;700&display=swap" rel="stylesheet">
  <style>
    * { box-sizing: border-box; }
    :root { --mlb-navy: #0C2340; --mlb-navy-light: #1a3a5c; --mlb-red: #BF0D3E; --mlb-red-light: #d4144a; --mlb-white: #FFFFFF; --mlb-off: #F5F5F0; }
    body { font-family: 'Source Sans 3', system-ui, sans-serif; max-width: 900px; margin: 0 auto; padding: 0; background: var(--mlb-off); color: var(--mlb-navy); min-height: 100vh; }
    .hero { background: linear-gradient(135deg, var(--mlb-navy) 0%, var(--mlb-navy-light) 100%); color: white; padding: 24px; border-bottom: 4px solid var(--mlb-red); }
    .hero h1 { font-family: 'Oswald', sans-serif; font-size: 1.75rem; font-weight: 700; margin: 0; letter-spacing: 0.04em; }
    .nav { padding: 14px 24px; background: var(--mlb-white); border-bottom: 2px solid #e8e8e8; }
    .nav a { color: var(--mlb-navy); font-weight: 600; margin-right: 16px; }
    .nav a:hover { color: var(--mlb-red); }
    .nav .league-link { padding: 6px 14px; background: var(--mlb-red); color: white; border-radius: 4px; }
    .nav .league-link:hover { background: var(--mlb-red-light); color: white; }
    .main { padding: 24px; }
    .main > p { margin: 0 0 20px 0; color: #444; }
    .team-block { margin: 20px 0; padding: 18px 22px; background: var(--mlb-white); border-left: 4px solid var(--mlb-red); border-radius: 4px; box-shadow: 0 2px 8px rgba(12,35,64,0.08); }
    .team-block h2 { margin: 0 0 12px 0; font-family: 'Oswald', sans-serif; font-size: 1.2rem; color: var(--mlb-navy); font-weight: 600; }
    .team-block ul { margin: 0; padding-left: 20px; }
    .team-block .none { color: #999; font-style: italic; }
  </style>
</head>
<body>
  <header class="hero"><h1>Keeper selections</h1><p style="margin:6px 0 0 0;opacity:0.9;font-size:0.95rem;">All teams</p></header>
  <div class="nav"><a href="{{ url_for('home') }}">← Home</a> <a href="{{ yahoo_league_url }}" target="_blank" rel="noopener" class="league-link">Yahoo League</a></div>
  <div class="main">
  <p>Managers submit keepers from their team page. Selections appear here.</p>
  {% for team in teams %}
  <div class="team-block">
    <h2>{{ team }}</h2>
    {% if selections.get(team) %}
    <ul>
      {% for player in selections[team] %}
      <li>{{ player }}</li>
      {% endfor %}
    </ul>
    {% else %}
    <p class="none">No keepers submitted yet.</p>
    {% endif %}
  </div>
  {% endfor %}
  </div>
</body>
</html>
"""


@app.route("/")
def home():
    by_team = roster_by_team()
    teams = sorted(by_team.keys())
    slugs = {t: team_to_slug(t) for t in teams}
    return render_template_string(
        HOME_HTML,
        teams=teams,
        team_slugs=slugs,
        yahoo_league_url=YAHOO_LEAGUE_URL,
    )


@app.route("/team/<team_slug>", methods=["GET", "POST"])
def manager(team_slug: str):
    by_team = roster_by_team()
    team = slug_to_team(team_slug, list(by_team.keys()))
    if not team:
        return "Team not found", 404
    hitters = by_team[team]["hitters"]
    pitchers = by_team[team]["pitchers"]
    selections = load_selections()
    selected = set(selections.get(team, []))

    msg = None
    msg_type = "success"
    if request.method == "POST":
        keepers = request.form.getlist("keeper")
        selections = load_selections()
        selections[team] = sorted(keepers)
        save_selections(selections)
        selected = set(keepers)
        msg = "Your keepers have been saved."

    return render_template_string(
        MANAGER_HTML,
        team=team,
        team_slug=team_slug,
        hitters=hitters,
        pitchers=pitchers,
        selected=selected,
        msg=msg,
        msg_type=msg_type,
        yahoo_league_url=YAHOO_LEAGUE_URL,
    )


@app.route("/commissioner")
def commissioner():
    by_team = roster_by_team()
    teams = sorted(by_team.keys())
    selections = load_selections()
    return render_template_string(
        COMMISSIONER_HTML,
        teams=teams,
        selections=selections,
        yahoo_league_url=YAHOO_LEAGUE_URL,
    )


if __name__ == "__main__":
    app.run(debug=True, port=5000)
