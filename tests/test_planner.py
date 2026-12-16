"""Sheet selection rules: unsolved, in band, graded easy to stretch."""

import codeforces as cf
import planner


def problem(name, rating, tags, contest_id):
    return {
        "contestId": contest_id,
        "index": "A",
        "name": name,
        "rating": rating,
        "tags": tags,
    }


def dp_problemset():
    """dp problems at 900..1500, plus one unrated and one off-topic."""
    return [
        problem("dp-easy", 900, ["dp"], 1),
        problem("dp-low", 1000, ["dp"], 2),
        problem("dp-solved", 1100, ["dp"], 3),
        problem("dp-mid", 1200, ["dp"], 4),
        problem("dp-high", 1300, ["dp"], 5),
        problem("dp-top", 1400, ["dp"], 6),
        problem("dp-out", 1500, ["dp"], 7),
        problem("dp-unrated", None, ["dp"], 8),
        problem("other-mid", 1200, ["greedy"], 9),
    ]


WEAK_DP = {"tag": "dp", "attempted": 10, "solved": 2, "accuracy": 20.0}


def solved_keys_for(problemset):
    return {cf.problem_key(p) for p in problemset if p["name"] == "dp-solved"}


def select_sheet(current_rating=1200, per_topic=4):
    problemset = dp_problemset()
    return planner.select_practice_problems(
        [WEAK_DP], problemset, solved_keys_for(problemset),
        current_rating=current_rating, per_topic=per_topic,
    )


def test_selection_excludes_solved_and_stays_in_band():
    names = [entry["name"] for entry in select_sheet()]
    assert "dp-solved" not in names   # already solved
    assert "dp-easy" not in names     # below the band
    assert "dp-out" not in names      # above the band
    assert "dp-unrated" not in names  # no rating
    assert "other-mid" not in names   # different tag
    assert names == ["dp-low", "dp-mid", "dp-high", "dp-top"]


def test_selection_ramps_difficulty():
    ratings = [entry["rating"] for entry in select_sheet()]
    assert ratings == sorted(ratings)


def test_selection_defaults_to_a_sane_band_for_unrated_users():
    sheet = select_sheet(current_rating=None)
    # unrated users get the band [800, 1200]
    assert [entry["rating"] for entry in sheet] == [900, 1000, 1200]


def test_spread_pick_takes_evenly_spaced_entries():
    entries = [{"rating": r} for r in (10, 20, 30, 40, 50, 60, 70)]
    picked = planner.spread_pick(entries, 3)
    assert [entry["rating"] for entry in picked] == [10, 40, 70]


def test_spread_pick_returns_all_when_short():
    entries = [{"rating": 1}, {"rating": 2}]
    assert len(planner.spread_pick(entries, 4)) == 2


def test_day_plan_splits_evenly():
    sheet = [{"name": f"p{i}"} for i in range(7)]
    days = planner.build_day_plan(sheet, days=3)
    assert [len(day) for day in days] == [3, 3, 1]
    assert days[0][0]["name"] == "p0"
    assert days[-1][-1]["name"] == "p6"


def test_day_plan_handles_empty_sheet():
    assert planner.build_day_plan([], days=7) == []


def test_day_plan_rejects_nonpositive_days():
    try:
        planner.build_day_plan([], days=0)
    except ValueError:
        return
    raise AssertionError("expected ValueError for days=0")


def test_prompt_contains_sheet_and_guardrails():
    sheet = [
        {
            "tag": "dp",
            "name": "dp-low",
            "rating": 1000,
            "url": "https://codeforces.com/problemset/problem/2/A",
        }
    ]
    day_plan = planner.build_day_plan(sheet, days=1)
    prompt = planner.sheet_to_prompt("someone", 1200, [WEAK_DP], day_plan)
    assert "dp" in prompt
    assert "dp-low" in prompt
    assert "Day 1" in prompt
    assert "Do not invent" in prompt
    assert "20.0%" in prompt
