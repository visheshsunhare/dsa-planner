"""The accuracy math: problems counted as problems, not submissions."""

import codeforces as cf

PROBLEM_A = {
    "contestId": 100,
    "index": "A",
    "name": "Easy",
    "tags": ["implementation", "math"],
}
PROBLEM_B = {"contestId": 100, "index": "B", "name": "Medium", "tags": ["dp", "math"]}
PROBLEM_C = {"contestId": 101, "index": "A", "name": "Greed", "tags": ["greedy"]}
PROBLEM_D = {"contestId": 101, "index": "B", "name": "Graph", "tags": ["graphs"]}


def submission(problem, verdict):
    return {"verdict": verdict, "problem": problem, "creationTimeSeconds": 1}


def submissions():
    # A: failed, then solved twice (a re-solve). B: two failures. C: solved. D: failed.
    return [
        submission(PROBLEM_A, "WRONG_ANSWER"),
        submission(PROBLEM_A, "OK"),
        submission(PROBLEM_A, "OK"),
        submission(PROBLEM_B, "WRONG_ANSWER"),
        submission(PROBLEM_B, "WRONG_ANSWER"),
        submission(PROBLEM_C, "OK"),
        submission(PROBLEM_D, "WRONG_ANSWER"),
    ]


def test_solved_counts_distinct_problems():
    assert cf.solved_problem_keys(submissions()) == {
        cf.problem_key(PROBLEM_A),
        cf.problem_key(PROBLEM_C),
    }


def test_problem_key_distinguishes_same_index_across_contests():
    assert cf.problem_key(PROBLEM_A) != cf.problem_key(PROBLEM_C)


def test_topic_stats_counts_problems_not_submissions():
    rows = {row["tag"]: row for row in cf.topic_stats(submissions())}
    # problem A was submitted three times but is one attempted problem per tag
    assert rows["math"] == {"tag": "math", "attempted": 2, "solved": 1, "accuracy": 50.0}
    assert rows["implementation"] == {
        "tag": "implementation",
        "attempted": 1,
        "solved": 1,
        "accuracy": 100.0,
    }
    assert rows["dp"] == {"tag": "dp", "attempted": 1, "solved": 0, "accuracy": 0.0}


def test_overall_accuracy():
    assert cf.overall_accuracy(submissions()) == 50.0


def test_weak_topics_flags_low_accuracy_and_filters_small_samples():
    rows = cf.topic_stats(submissions())
    # every tag here has fewer than 5 problems, so the sample filter must
    # find nothing even though some tags sit at 0%
    assert cf.weak_topics(rows, overall_pct=50.0) == []
    strict = cf.weak_topics(rows, overall_pct=50.0, min_attempted=1)
    assert [row["tag"] for row in strict] == ["dp", "graphs"]


def test_verdict_counts():
    assert cf.verdict_counts(submissions()) == {"WRONG_ANSWER": 4, "OK": 3}


def test_practice_problem_key_falls_back_to_problemset_name():
    practice = {"problemsetName": "acmsguru", "index": "1", "name": "X", "tags": ["math"]}
    assert cf.problem_key(practice).startswith("acmsguru-")
