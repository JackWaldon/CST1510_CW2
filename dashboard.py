import pandas as pd
import plotly.express as px
import streamlit as st

from models import Statistics


def show_dashboard_page(db, user):
    st.header("Dashboard")

    watchlist = db.get_watchlist(user)
    stats = Statistics(watchlist)
    counts = stats.count_by_status()
    average = stats.average_rating()

    col1, col2, col3 = st.columns(3)
    col1.metric("Anime in database", db.count_anime())
    col2.metric("In my watchlist", len(watchlist))
    col3.metric("Episodes watched", stats.total_episodes_watched())

    col4, col5, col6, col7 = st.columns(4)
    col4.metric("Completed", counts["completed"])
    col5.metric("Watching", counts["watching"])
    col6.metric("Plan to watch", counts["plan to watch"])
    col7.metric("Average rating", average if average is not None else "N/A")

    if len(watchlist) == 0:
        st.info("Add anime to your watchlist to see your charts.")
        return

    st.subheader("Watchlist by status")
    status_df = pd.DataFrame({
        "Status": list(counts.keys()),
        "Count": list(counts.values()),
    })
    st.plotly_chart(px.bar(status_df, x="Status", y="Count"))

    st.subheader("Favourite genres")
    genres = stats.favourite_genres(8)
    if genres:
        genre_df = pd.DataFrame(genres, columns=["Genre", "Anime"])
        genre_fig = px.bar(genre_df, x="Anime", y="Genre", orientation="h")
        genre_fig.update_layout(yaxis={"categoryorder": "total ascending"})
        st.plotly_chart(genre_fig)

    st.subheader("Viewing progress")
    progress_rows = []
    for entry in watchlist.entries.values():
        percent = entry.progress_percent()
        if percent is not None:
            progress_rows.append({"Title": entry.anime.title,
                                  "Progress (%)": percent})
    if progress_rows:
        progress_df = pd.DataFrame(progress_rows)
        st.plotly_chart(px.bar(progress_df, x="Progress (%)", y="Title",
                               orientation="h", range_x=[0, 100]))
    else:
        st.caption("Progress can't be shown because episode totals are unknown.")