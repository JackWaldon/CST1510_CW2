import pandas as pd
import streamlit as st

from models import VALID_STATUSES



def show_browse_page(db, user):
    st.header("Browse anime")

    text = st.text_input("Search by title")
    genre = st.selectbox("Genre", ["All"] + db.get_genres())
    min_rating = st.slider("Minimum rating", 0.0, 10.0, 0.0, step=0.5)

    earliest, latest = db.get_year_range()
    years = st.slider("Release year", earliest, latest, (earliest, latest))

    year_from, year_to = None, None
    if years != (earliest, latest):
        year_from, year_to = years

    results = db.search_anime(
        text=text.strip(),
        genre=None if genre == "All" else genre,
        min_rating=min_rating,
        year_from=year_from,
        year_to=year_to,
    )

    if not results:
        st.info("No anime match those filters.")
        return

    st.caption(f"Showing {len(results)} anime (best rated first, maximum 50).")
    table = pd.DataFrame([{
        "Title": a.title,
        "Type": a.anime_type,
        "Year": a.release_year if a.release_year is not None else "N/A",
        "Rating": a.rating,
        "Episodes": a.episodes if a.episodes is not None else "N/A",
        "Genres": a.genres,
    } for a in results])
    st.dataframe(table, use_container_width=True, hide_index=True)

    st.subheader("Add to my watchlist")
    titles = {a.anime_id: str(a) for a in results}
    anime_id = st.selectbox("Anime", list(titles), format_func=lambda i: titles[i])
    status = st.selectbox("Status", VALID_STATUSES)
    if st.button("Add to watchlist"):
        try:
            db.add_to_watchlist(user.user_id, anime_id, status)
            st.success(f"Added {titles[anime_id]} as '{status}'.")
        except ValueError as error:
            st.error(str(error))