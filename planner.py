"""Picks practice problems for weak tags and lays them out by day.

No LLM here on purpose: selection is deterministic and testable. The
LLM only narrates what this module picks.
"""

import math

from codeforces import problem_key, problem_url

DEFAULT_PER_TOPIC = 4


def spread_pick(sorted_entries, count):
    """Evenly spaced picks from a rating-sorted list, so difficulty ramps."""
    if count <= 0 or not sorted_entries:
        return []
    if len(sorted_entries) <= count:
        return list(sorted_entries)
    step = (len(sorted_entries) - 1) / (count - 1)
    return [sorted_entries[round(index * step)] for index in range(count)]


def to_sheet_entry(problem, tag):
    return {
        "tag": tag,
        "name": problem["name"],
        "rating": problem["rating"],
        "url": problem_url(problem),
    }


def select_practice_problems(
    weak_rows, problemset, solved_keys, current_rating, per_topic=DEFAULT_PER_TOPIC
):
    """For each weak tag: unsolved problems in the +/-200 rating band,
    spread so the tag goes from comfortable to stretch.
    """
    center = current_rating or 1000
    low, high = center - 200, center + 200
    sheet = []
    for row in weak_rows:
        candidates = []
        for problem in problemset:
            rating = problem.get("rating")
            # unrated problems are skipped, their difficulty is a guess
            if rating is None or not low <= rating <= high:
                continue
            if row["tag"] not in (problem.get("tags") or []):
                continue
            if problem_key(problem) in solved_keys:
                continue
            candidates.append(to_sheet_entry(problem, row["tag"]))
        candidates.sort(key=lambda entry: (entry["rating"], entry["name"]))
        sheet.extend(spread_pick(candidates, per_topic))
    return sheet


def build_day_plan(sheet, days=7):
    """Split into themed days. The sheet is topic-ordered, so slicing
    keeps each day on one concept.
    """
    if days <= 0:
        raise ValueError("days must be a positive integer")
    if not sheet:
        return []
    per_day = max(1, math.ceil(len(sheet) / days))
    day_plan = [sheet[i : i + per_day] for i in range(0, len(sheet), per_day)]
    return day_plan[:days]


PROMPT_HEADER = (
    "You are a competitive programming coach writing a practice plan for "
    "one student. Using only the data below, write a short markdown plan. "
    "For each day: the concept to focus on, one sentence on why these "
    "problems fit, and the day's problem names as a list. Do not invent "
    "problems that are not in the sheet. Do not write code or full "
    "solutions."
)


def sheet_to_prompt(handle, current_rating, weak_rows, day_plan):
    """The prompt is fully determined by the sheet, so identical sheets
    can reuse the same LLM answer from cache.
    """
    lines = [
        PROMPT_HEADER,
        "",
        f"Handle: {handle}",
        f"Current rating: {current_rating or 'unrated'}",
        "",
        "Weak areas (tag, attempted, solved, accuracy %):",
    ]
    for row in weak_rows:
        lines.append(
            f"- {row['tag']}: {row['attempted']} attempted, "
            f"{row['solved']} solved, {row['accuracy']}%"
        )
    lines.append("")
    lines.append("Practice sheet by day:")
    for day_number, day in enumerate(day_plan, start=1):
        lines.append(f"Day {day_number}:")
        for entry in day:
            lines.append(
                f"- {entry['name']} (rating {entry['rating']}, "
                f"tag {entry['tag']})"
            )
    return "\n".join(lines)
