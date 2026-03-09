"""
Keeper rules for fantasy baseball league.

- Min keeper round: 16 (FA/late picks start at 16)
- All players (drafted or FA): max 5 keeper seasons, then return to draft
- Grandfathered: players already at max get one final season; they move up rounds
  per the new system for that year, then return to draft.
- Rounds 1–3: can only be kept in Round 1 (no lower)
- After 3 years with team: acceleration increases by 1 round per year
- Cut then FA pickup: if Team A cuts a player and Team B picks them up as a FA,
  keeper status is unchanged (Team B gets same round/years as Team A had).
- MLB rookie-eligible (by AB/IP): can be kept up to Round 25 (see rookies_2026.csv).
"""

MIN_KEEPER_ROUND = 16
ROOKIE_KEEPER_ROUND = 25  # MLB rookie-eligible players (by AB/IP) can be kept up to Round 25
MAX_KEEPER_YEARS_FA = 5      # 5 keeper seasons
MAX_KEEPER_YEARS_DRAFTED = 5  # 5 seasons (same as FA)


def base_round_increase(round_kept: int) -> int:
    """
    Rounds moved "up" (better draft cost) per year, by current keeper round.
    Higher return = steeper cost increase next year (round number goes down less).
    """
    if round_kept <= 0:
        raise ValueError("round_kept must be positive")
    if round_kept <= 3:
        return 0  # Stay in Round 1, never go lower
    if round_kept <= 6:
        return 2  # Rounds 4-6: move up 2 per year
    if round_kept <= 10:
        return 3  # Rounds 7-10: move up 3 per year
    if round_kept <= 15:
        return 4  # Rounds 11-15: move up 4 per year
    return 5  # Round 16+: move up 5 per year


def round_increase(round_kept: int, years_kept_so_far: int) -> int:
    """
    Effective round increase for next year (after 3 years kept, add +1).
    """
    inc = base_round_increase(round_kept)
    if years_kept_so_far >= 3:
        inc += 1
    return inc


def _max_keeper_years(is_free_agent: bool) -> int:
    return MAX_KEEPER_YEARS_FA if is_free_agent else MAX_KEEPER_YEARS_DRAFTED


def next_keeper_round(
    current_round: int,
    years_kept_so_far: int,
    *,
    is_free_agent: bool = False,
) -> int:
    """
    Round at which the player would be kept next year (1-based).
    Returns 0 only if the player has no eligibility left (e.g. already used final year).
    Grandfathered players (at max) move up rounds per normal rules and get that
    round for their one final season.
    """
    max_years = _max_keeper_years(is_free_agent)
    inc = round_increase(current_round, years_kept_so_far)
    next_round = current_round - inc
    if next_round <= 3:
        next_round = 1  # Rounds 1-3 cap at Round 1
    else:
        next_round = max(1, next_round)
    # If at max, they're grandfathered: return the advanced round (final year).
    # Only return 0 if we're past eligibility (e.g. years_kept_so_far > max).
    if years_kept_so_far > max_years:
        return 0
    return next_round


def years_remaining(years_kept_so_far: int, *, is_free_agent: bool = False) -> int:
    """
    Number of years left (including upcoming season) before player must return to draft.
    Once they've completed their max years (e.g. kept for final time in 2025), they have 0 left for 2026.
    """
    max_years = _max_keeper_years(is_free_agent)
    if years_kept_so_far >= max_years:
        return 0  # Already used final year; cannot keep again
    return max_years - years_kept_so_far


def is_grandfathered(years_kept_so_far: int, *, is_free_agent: bool = False) -> bool:
    """True if the player is in their final year of keeper eligibility (exactly 1 year left)."""
    max_years = _max_keeper_years(is_free_agent)
    return years_kept_so_far == max_years - 1


def keeper_schedule(
    starting_round: int,
    *,
    is_free_agent: bool = False,
) -> list[tuple[int, int]]:
    """
    Full keeper schedule: list of (year_index, round) for each year of eligibility.
    year_index is 1-based (Year 1, Year 2, ...). Round 0 means cannot be kept.

    Drafted: 5 seasons (Year 1 = draft, Years 2–5 = keep; Year 6 cannot be kept).
    Free agent: 5 seasons (Years 1–5 = keep at 16, 11, 7, 3, 1).

    If is_free_agent, Year 1 is always MIN_KEEPER_ROUND (16).
    Otherwise Year 1 is starting_round (draft round).
    """
    max_years = _max_keeper_years(is_free_agent)
    round_kept = MIN_KEEPER_ROUND if is_free_agent else starting_round
    schedule = []
    for year in range(1, max_years + 1):
        schedule.append((year, round_kept))
        next_r = next_keeper_round(round_kept, year, is_free_agent=is_free_agent)
        if next_r == 0:
            break
        round_kept = next_r
    return schedule
