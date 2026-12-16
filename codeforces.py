"""Small wrapper around the public Codeforces API plus analysis helpers."""

import time
from collections import Counter

import requests

API_BASE = "https://codeforces.com/api"
PAGE_SIZE = 500


class CodeforcesError(Exception):
    """Base for everything that goes wrong talking to Codeforces."""


class HandleNotFoundError(CodeforcesError):
    """Handle doesn't exist."""


class ApiUnavailableError(CodeforcesError):
    """API unreachable or throttling us."""


def _get(endpoint, params):
    # the public API 503s every now and then, so retry a couple of times
    # before giving up
    last_error = None
    for attempt in range(3):
        try:
            response = requests.get(
                f"{API_BASE}/{endpoint}", params=params, timeout=10
            )
        except requests.RequestException:
            last_error = ApiUnavailableError(
                "Could not reach Codeforces. Check your connection."
            )
            time.sleep(1.5**attempt)
            continue

        if response.status_code == 503:
            last_error = ApiUnavailableError(
                "Codeforces is throttling requests. Try again in a minute."
            )
            time.sleep(1.5**attempt)
            continue

        try:
            payload = response.json()
        except ValueError:
            raise CodeforcesError(
                f"Unexpected response from Codeforces (HTTP {response.status_code})."
            )

        if payload.get("status") == "OK":
            return payload["result"]

        # a bad handle still returns HTTP 200, with status FAILED + a comment
        comment = payload.get("comment", "Unknown Codeforces API error")
        if "not found" in comment.lower():
            raise HandleNotFoundError("Handle not found on Codeforces.")
        raise CodeforcesError(comment)

    raise last_error or ApiUnavailableError("Codeforces API failed.")


def fetch_user_info(handle):
    return _get("user.info", {"handles": handle})[0]


def fetch_submissions(handle, max_submissions=2000):
    """Recent submissions, newest first. 2000 covers most student profiles."""
    submissions = []
    while len(submissions) < max_submissions:
        batch = _get(
            "user.status",
            {
                "handle": handle,
                "from": len(submissions) + 1,
                "count": min(PAGE_SIZE, max_submissions - len(submissions)),
            },
        )
        submissions.extend(batch)
        if len(batch) < PAGE_SIZE:
            break
    return submissions


def fetch_problemset():
    """All problems with tags and ratings. One big call, cached by the UI."""
    return _get("problemset.problems", {})["problems"]


# --- stats over the submissions ---


def problem_key(problem):
    # practice problems have no contestId, so fall back to the problemset
    # name; the display name alone is not unique
    origin = problem.get("contestId") or problem.get("problemsetName") or "gym"
    return f"{origin}-{problem.get('index', '')}"


def problem_url(problem):
    if problem.get("contestId"):
        return (
            "https://codeforces.com/problemset/problem/"
            f"{problem['contestId']}/{problem['index']}"
        )
    return None


def solved_problem_keys(submissions):
    """Distinct solved problems, so re-solves don't inflate the stats."""
    solved = set()
    for submission in submissions:
        if submission.get("verdict") == "OK":
            solved.add(problem_key(submission["problem"]))
    return solved


def verdict_counts(submissions):
    return dict(
        Counter(submission.get("verdict", "TESTING") for submission in submissions)
    )


def topic_stats(submissions):
    """Per tag: problems attempted, solved, accuracy.

    Counted per problem, not per submission, and a problem with several
    tags contributes to each of them, same as Codeforces does.
    """
    attempted_by_tag = {}
    for submission in submissions:
        problem = submission["problem"]
        key = problem_key(problem)
        for tag in problem.get("tags") or ["untagged"]:
            attempted_by_tag.setdefault(tag, set()).add(key)

    solved_keys = solved_problem_keys(submissions)
    rows = []
    for tag, problems in attempted_by_tag.items():
        solved = len(problems & solved_keys)
        rows.append(
            {
                "tag": tag,
                "attempted": len(problems),
                "solved": solved,
                "accuracy": round(100.0 * solved / len(problems), 1),
            }
        )
    rows.sort(key=lambda row: (-row["attempted"], row["tag"]))
    return rows


def overall_accuracy(submissions):
    attempted = {problem_key(s["problem"]) for s in submissions}
    solved = solved_problem_keys(submissions)
    if not attempted:
        return 0.0
    return round(100.0 * len(attempted & solved) / len(attempted), 1)


def weak_topics(topic_rows, overall_pct, min_attempted=5, limit=10):
    """Tags worse than the user's own average.

    min_attempted keeps small samples out: one failed problem would
    otherwise read as 0%.
    """
    candidates = [
        row
        for row in topic_rows
        if row["attempted"] >= min_attempted and row["accuracy"] < overall_pct
    ]
    candidates.sort(key=lambda row: (row["accuracy"], -row["attempted"]))
    return candidates[:limit]
