"""
Keeper cost calculator: next round, years left, and full schedule.
Use this to compare keeper cost vs. expected value (e.g. from projections).
"""

from typing import Optional

from keeper_rules import (
    MIN_KEEPER_ROUND,
    MAX_KEEPER_YEARS_DRAFTED,
    next_keeper_round,
    years_remaining,
    keeper_schedule,
)


def summarize_player(
    current_round: int,
    years_kept_so_far: int,
    *,
    name: Optional[str] = None,
    is_free_agent: bool = False,
) -> dict:
    """
    Returns a dict with next_round, years_remaining, and whether they can be kept.
    """
    next_r = next_keeper_round(
        current_round, years_kept_so_far, is_free_agent=is_free_agent
    )
    rem = years_remaining(years_kept_so_far, is_free_agent=is_free_agent)
    return {
        "name": name,
        "current_round": current_round,
        "years_kept_so_far": years_kept_so_far,
        "next_keeper_round": next_r if next_r else None,
        "years_remaining": rem,
        "can_keep": next_r is not None and rem > 0,
    }


def print_schedule(starting_round: int, *, is_free_agent: bool = False) -> None:
    """Print the full keeper schedule for a starting round (or FA)."""
    schedule = keeper_schedule(starting_round, is_free_agent=is_free_agent)
    label = "FA (Round 16)" if is_free_agent else f"Round {starting_round}"
    print(f"Keeper schedule ({label})")
    print("-" * 28)
    for year, rnd in schedule:
        print(f"  Year {year}: Round {rnd}")
    # After max seasons, show next year cannot be kept
    if len(schedule) == MAX_KEEPER_YEARS_DRAFTED:
        print(f"  Year {MAX_KEEPER_YEARS_DRAFTED + 1}: Cannot be kept (return to draft pool)")
    print()


if __name__ == "__main__":
    # Example 1: Free agent
    print_schedule(16, is_free_agent=True)

    # Example 2: Drafted Round 10
    print_schedule(10, is_free_agent=False)

    # Example 3: Drafted Round 5
    print_schedule(5, is_free_agent=False)

    # One-off: "I have this player in Round 7, kept 2 years so far"
    info = summarize_player(7, 2, name="Example Player")
    print("One-off summary (Round 7, 2 years kept):")
    for k, v in info.items():
        print(f"  {k}: {v}")
