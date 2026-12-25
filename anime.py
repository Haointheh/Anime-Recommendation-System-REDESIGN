import ast
import html
import pickle
import random
import re
from pathlib import Path

import pandas as pd
import streamlit as st
from sklearn.feature_extraction.text import TfidfVectorizer

ROOT = Path(__file__).parent
ADULT = {"Hentai"}

st.set_page_config(page_title="Anime recommendations", page_icon="🎐", layout="wide")

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Dela+Gothic+One&family=Zen+Kaku+Gothic+New:wght@400;500;700&display=swap');
.stApp, .stApp p, .stApp label, .stApp button { font-family: 'Zen Kaku Gothic New', sans-serif; }
.block-container { max-width: 1120px; padding-top: 3.5rem; }
.stApp h1, .stApp h2 { font-family: 'Dela Gothic One', sans-serif; font-weight: 400; color: #14193A; }
.stApp h1 { font-size: clamp(2rem, 5vw, 3.4rem); line-height: 1.15; }
.stApp h2 { font-size: 1.4rem; }
.poster { width: 100%; aspect-ratio: 2/3; object-fit: cover; border-radius: 6px; background: #C9DBF2; display: block; }
.name { font-weight: 700; line-height: 1.3; height: 2.6em; overflow: hidden; margin-top: .5rem;
        display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; }
.name a { color: inherit; text-decoration: none; }
.name a:hover { text-decoration: underline; }
.facts { font-size: .85rem; color: #485078; line-height: 1.4; }
.tags { height: 2.8em; overflow: hidden; }
.synopsis { max-width: 68ch; line-height: 1.7; }
</style>
""", unsafe_allow_html=True)


def find(name):
    for path in (ROOT / "artifacts" / name, ROOT / name):
        if path.exists():
            return path
    return None


@st.cache_resource(show_spinner="Loading the anime library…")
def load():
    with open(find("Alist.pkl"), "rb") as f:
        animes = pickle.load(f).reset_index(drop=True)
    info = pd.read_csv(find("myanimelist.csv")).drop_duplicates("uid").set_index("uid")
    info["genres"] = info["genre"].apply(ast.literal_eval)

    similarity_file = find("similarity.pkl")
    if similarity_file:
        with open(similarity_file, "rb") as f:
            matrix, precomputed = pickle.load(f), True
    else:
        vectorizer = TfidfVectorizer(max_features=20000, stop_words="english")
        matrix, precomputed = vectorizer.fit_transform(animes["combined"].fillna("")), False

    # first row per uid, and only titles that have details
    library = animes.drop_duplicates("uid")
    library = library[library["uid"].isin(info.index)]
    return animes, info, library, matrix, precomputed


animes, info, library, matrix, precomputed = load()
titles = dict(zip(library["uid"], library["title"]))
rows = dict(zip(library["uid"], library.index))


def franchise(title):
    """Rough series name, so sequels and specials can be hidden."""
    base = re.split(r":| - | season\b| movie\b| ova\b| specials?\b|\(| \d+(?:st|nd|rd|th)?\b| [ivx]+$",
                    title.lower())[0]
    return re.sub(r"[^a-z0-9 ]", "", base).strip() or title.lower()


def recommend(uid, count, min_score, hide_series, adult):
    row = rows[uid]
    scores = matrix[row] if precomputed else (matrix @ matrix[row].T).toarray().ravel()
    order = pd.Series(scores).sort_values(ascending=False, kind="stable").index
    mine = franchise(titles[uid])
    picks, seen = [], {uid}
    for i in order:
        other = animes.at[i, "uid"]
        if other in seen or other not in info.index:
            continue
        seen.add(other)
        item = info.loc[other]
        if not adult and ADULT & set(item["genres"]):
            continue
        if min_score and not item["score"] >= min_score:
            continue
        if hide_series and franchise(item["title"]) == mine:
            continue
        picks.append(other)
        if len(picks) == count:
            break
    return picks


def facts(item):
    parts = []
    if pd.notna(item["score"]):
        parts.append(f"★ {item['score']:.2f}")
    if pd.notna(item["episodes"]):
        n = int(item["episodes"])
        parts.append(f"{n} episode{'s' if n != 1 else ''}")
    return ", ".join(parts) or "Not rated yet"


def poster(item):
    if pd.isna(item["img_url"]):
        return '<div class="poster"></div>'
    return f'<img class="poster" src="{html.escape(item["img_url"])}" alt="" loading="lazy">'


def pick(uid):
    st.session_state.selected = uid


def surprise(adult):
    good = [u for u in titles
            if info.at[u, "score"] >= 7.5 and (adult or not ADULT & set(info.at[u, "genres"]))]
    pick(random.choice(good))


st.title("What should you watch next?")
st.write("Choose an anime you liked and get others with a similar story and genres.")

with st.sidebar:
    st.header("Filters")
    count = st.slider("Number of results", 5, 30, 15, step=5)
    min_score = st.slider("Minimum rating", 0.0, 9.0, 0.0, step=0.5)
    hide_series = st.toggle("Hide sequels and spin-offs", value=True)
    adult = st.toggle("Include adult titles", value=False)

options = sorted((u for u in titles if adult or not ADULT & set(info.at[u, "genres"])),
                 key=lambda u: titles[u].lower())
if st.session_state.get("selected") not in options:
    st.session_state.selected = None

search, lucky = st.columns([4, 1], vertical_alignment="bottom")
search.selectbox("Anime you liked", options, key="selected", index=None,
                 format_func=titles.get, placeholder="Start typing a title")
lucky.button("Surprise me", on_click=surprise, args=(adult,), width="stretch")

uid = st.session_state.selected
if uid is None:
    st.subheader("Or start with a popular one")
    shown = [u for u in info.sort_values("members", ascending=False).index
             if u in titles and u in options][:10]
else:
    item = info.loc[uid]
    left, right = st.columns([1, 4], gap="large")
    left.markdown(poster(item), unsafe_allow_html=True)
    with right:
        st.header(item["title"])
        st.write(facts(item) + ". " + ", ".join(item["genres"]))
        text = "" if pd.isna(item["synopsis"]) else item["synopsis"]
        text = " ".join(text.replace("[Written by MAL Rewrite]", "").split())
        short = text if len(text) <= 420 else text[:420].rsplit(" ", 1)[0] + "…"
        st.markdown(f'<p class="synopsis">{html.escape(short or "No synopsis available.")}</p>',
                    unsafe_allow_html=True)
        st.link_button("View on MyAnimeList", item["link"])
    st.subheader("You might also like")
    shown = recommend(uid, count, min_score, hide_series, adult)
    if not shown:
        st.info("Nothing matches these filters. Lower the minimum score in the sidebar.")

with st.container(horizontal=True, gap="medium"):
    for other in shown:
        item = info.loc[other]
        with st.container(width=155, key=f"card_{other}", gap="small"):
            st.markdown(
                f'{poster(item)}<div class="name"><a href="{html.escape(item["link"])}" target="_blank">'
                f'{html.escape(item["title"])}</a></div><div class="facts">{facts(item)}</div>'
                f'<div class="facts tags">{html.escape(", ".join(item["genres"][:3]))}</div>',
                unsafe_allow_html=True)
            st.button("Find similar", key=f"similar_{other}", on_click=pick, args=(other,), width="stretch")
