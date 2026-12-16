"""AI DSA Practice Planner."""

import streamlit as st

import codeforces as cf
import gemini
import planner

CACHE_TTL_SECONDS = 600
DAYS = 7
PROBLEMS_PER_DAY = 3


@st.cache_data(ttl=CACHE_TTL_SECONDS)
def load_profile(handle):
    return cf.fetch_user_info(handle)


@st.cache_data(ttl=CACHE_TTL_SECONDS)
def load_submissions(handle):
    return cf.fetch_submissions(handle)


@st.cache_data(ttl=3600)
def load_problemset():
    # the problemset changes rarely, an hour of cache is plenty
    return cf.fetch_problemset()


@st.cache_data(ttl=CACHE_TTL_SECONDS)
def load_coach_notes(prompt, api_key):
    # cached by prompt, so an identical sheet reuses the same notes
    # instead of spending Gemini quota
    return gemini.generate_plan(prompt, api_key)


def default_api_key():
    try:
        return st.secrets["gemini_api_key"]
    except (KeyError, FileNotFoundError):
        return ""


st.title("AI DSA Practice Planner")
st.caption(
    "Weak Codeforces areas in, a graded day-by-day practice sheet out, "
    "with optional LLM coaching notes on top."
)

with st.sidebar:
    handle = st.text_input("Codeforces handle", placeholder="e.g. tourist").strip()
    analyze = st.button("Analyze", type="primary")
    st.divider()
    api_key = st.text_input(
        "Gemini API key (optional)", value=default_api_key(), type="password"
    ).strip()
    st.caption(
        "Free key at aistudio.google.com. Without a key you still get the "
        "sheet, only without coaching notes."
    )

# remember which handle we loaded so widget reruns don't wipe the page
if analyze:
    st.session_state["loaded_handle"] = handle

if not handle:
    st.info("Enter a Codeforces handle to build a practice sheet.")
    st.stop()

if st.session_state.get("loaded_handle") != handle:
    st.info(f"Press **Analyze** to plan for `{handle}`.")
    st.stop()

try:
    profile = load_profile(handle)
    submissions = load_submissions(handle)
except cf.HandleNotFoundError:
    st.error(f"`{handle}` was not found on Codeforces. Check the spelling.")
    st.stop()
except cf.CodeforcesError as error:
    st.error(str(error))
    st.stop()

if not submissions:
    st.warning("This handle has no visible submissions to analyse.")
    st.stop()

topic_rows = cf.topic_stats(submissions)
accuracy = cf.overall_accuracy(submissions)
weak_rows = cf.weak_topics(topic_rows, accuracy, limit=5)

if not weak_rows:
    st.success("No weak areas found: nothing is below your overall accuracy.")
    st.stop()

solved_keys = cf.solved_problem_keys(submissions)
current_rating = profile.get("rating")
problemset = load_problemset()
sheet = planner.select_practice_problems(
    weak_rows, problemset, solved_keys, current_rating
)[:DAYS * PROBLEMS_PER_DAY]

col1, col2, col3, col4 = st.columns(4)
col1.metric("Current rating", current_rating or "unrated")
col2.metric("Overall accuracy", f"{accuracy}%")
col3.metric("Weak tags", len(weak_rows))
col4.metric("Problems in sheet", len(sheet))

if not sheet:
    st.warning(
        "No unsolved problems left in your rating band. Push your rating "
        "in a contest and come back."
    )
    st.stop()

st.subheader("Your practice sheet")
st.dataframe(sheet, use_container_width=True, hide_index=True)
st.caption(
    "Rules: unsolved, rated within 200 of your rating, spread by "
    "difficulty per tag, one theme per day."
)

with st.expander("How the sheet is picked (deterministic)"):
    st.markdown(
        "1. Weak tags: accuracy below your overall accuracy, at least 5 "
        "problems attempted.\n"
        "2. Per weak tag: every unsolved problem rated between your "
        "rating minus 200 and plus 200.\n"
        "3. Spread evenly by rating so difficulty ramps inside each "
        "tag.\n"
        "\n"
        "No LLM picks problems. The LLM only writes the coaching notes "
        "for the days below, from this exact sheet."
    )

day_plan = planner.build_day_plan(sheet, days=DAYS)

st.subheader("Day-by-day plan")
prompt = planner.sheet_to_prompt(handle, current_rating, weak_rows, day_plan)
if api_key:
    try:
        st.markdown(load_coach_notes(prompt, api_key))
    except gemini.GeminiError as error:
        st.warning(
            f"Coach notes unavailable: {error} The sheet above is still "
            "yours to work through."
        )
else:
    st.info(
        "Add a free Gemini API key in the sidebar to get coaching notes "
        "for each day. Get one at aistudio.google.com."
    )
