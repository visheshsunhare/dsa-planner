# AI DSA Practice Planner

Turns a Codeforces handle into a graded, day-by-day practice sheet for
the tags you are weakest at, with optional LLM coaching notes on top.

**Live demo:** add the Streamlit Community Cloud URL here after deploying.

## Screenshots

Add a screenshot of the sheet and one of the coaching notes after your
first run.

## How it works

1. Pulls your recent submissions through the public Codeforces API.
2. Finds your weak tags: accuracy below your overall accuracy, at least
   5 problems attempted.
3. For each weak tag, picks unsolved problems rated within 200 of your
   current rating, spread evenly so difficulty ramps.
4. Splits them into themed days and, if you add a free Gemini API key,
   asks the LLM to write the coaching notes for each day.

Problem selection is deterministic Python, unit tested. The LLM only
narrates the plan; it cannot invent problems, and the app works fully
without a key.

## Free API key (optional, for coaching notes)

1. Go to aistudio.google.com and create an API key (free).
2. Paste it in the sidebar, or put it in `.streamlit/secrets.toml`:

   ```
   gemini_api_key = "your-key"
   ```

The model used for coaching notes is set in `gemini.py`
(`DEFAULT_MODEL`). If Google renames its models, point it at a current
one.

## Stack

Python 3.10+, Streamlit, requests. Data: public Codeforces API. Coaching
notes: Gemini API called over plain REST, no SDK.

## Run it locally

```
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt
.venv\Scripts\python -m pytest
.venv\Scripts\streamlit run app.py
```

## Deploy it free (Streamlit Community Cloud)

1. Push this repository to GitHub.
2. Go to share.streamlit.io, sign in with GitHub, and click New app.
3. Pick this repository, the main branch, and `app.py` as the main file.
4. In the app's Settings, under Secrets, add `gemini_api_key = "your-key"`
   so the deployed version writes coaching notes.
5. Put the public URL back in this README.

## Tests

```
.venv\Scripts\python -m pytest
```

The tests pin the selection rules: unsolved only, inside the rating
band, graded from comfortable to stretch, even day splits, and a prompt
that forbids the LLM from inventing problems.
