# Anime Recommendation System

A content-based recommender built with Python and Streamlit. Pick an anime you liked and get others with a similar story and genres.

## Features

- Search by title, or use **Surprise me** for a random anime rated 7.5 or higher
- Popular titles (by MyAnimeList member count) on the start screen
- Poster, score, episodes, genres and synopsis from the dataset
- **Find similar** on any result to keep exploring
- Filters: number of results, minimum score, hide sequels and spin-offs, include adult titles
- Redesigned layout with a selected-anime panel and a wrapping poster grid
- Posters and details load from the CSV instead of live API calls
- Runs without `similarity.pkl`

## How recommendations work

1. `Alist.pkl` holds each anime's ID, title and a `combined` text field used to describe its content.
2. TF-IDF turns that text into vectors, and cosine similarity ranks every anime against the selected one. If `artifacts/similarity.pkl` exists, its precomputed scores are used instead.
3. The app walks down the ranked list, skipping titles that fail the filters, until it has enough results or runs out.

## Minimum score filter

The score is the MyAnimeList user score out of 10. It filters results without changing similarity scores or their order. At 0, unrated anime are allowed; above 0, they are hidden. A high minimum can bring in less similar titles.

## Setup

    pip install -r requirements.txt
    streamlit run anime.py

## Project files

| File                     | Purpose                                                    |
| ------------------------ | ---------------------------------------------------------- |
| `anime.py`               | Streamlit app and recommendation logic                     |
| `Alist.pkl`              | Prepared text for each anime (also read from `artifacts/`) |
| `myanimelist.csv`        | Anime details and poster links                             |
| `.streamlit/config.toml` | Theme colours                                              |
| `requirements.txt`       | Dependencies                                               |

## Limitations

- Similarity is based on text and genres, not on user ratings or viewing history.
- Hiding sequels and spin-offs relies on title matching, so some may slip through.
- Poster images need an internet connection.
- Only load pickle files you trust.

## Authors

- Shradha Rai
- Renila Pradhan

# Demo images
![alt text](1798208684894_image.png)
![alt text](1798208692432_image.png)