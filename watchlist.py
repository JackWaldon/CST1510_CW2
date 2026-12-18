import pandas as pd
import streamlit as st

from models import VALID_STATUSES


def show_watchlist_page(db, user):
    st.header("My watchlist")

    message = st.session_state.pop("flash", None)
    if message:
        st.success(message)

    watchlist = db.get_watchlist(user)
    if len(watchlist) == 0:
        st.info("Your watchlist is empty. Add some anime from the Browse page.")
        return

    status_filter = st.selectbox("Show", ["All"] + VALID_STATUSES)
    if status_filter == "All":
        entries = list(watchlist.entries.values())
    else:
        entries = watchlist.get_by_status(status_filter)

    if not entries:
        st.info(f"Nothing with the status '{status_filter}'.")
        return

    table = pd.DataFrame([{
        "Title": e.anime.title,
        "Status": e.status,
        "Progress": f"{e.episodes_watched} / "
                    f"{e.anime.episodes if e.anime.episodes is not None else '?'}",
        "My rating": e.personal_rating if e.personal_rating is not None else "-",
        "Notes": e.notes,
    } for e in entries])
    st.dataframe(table, use_container_width=True, hide_index=True)

    st.subheader("Update an entry")
    titles = {e.anime.anime_id: e.anime.title for e in entries}
    anime_id = st.selectbox("Choose anime", list(titles),
                            format_func=lambda i: titles[i])
    entry = watchlist.get(anime_id)

    new_status = st.selectbox(
        "Status", VALID_STATUSES,
        index=VALID_STATUSES.index(entry.status), key=f"status_{anime_id}")
    new_progress = st.number_input(
        "Episodes watched", min_value=0, max_value=entry.anime.episodes,
        value=entry.episodes_watched, step=1, key=f"progress_{anime_id}")
    new_rating = st.number_input(
        "My rating (0 = not rated)", min_value=0, max_value=10,
        value=entry.personal_rating or 0, step=1, key=f"rating_{anime_id}")
    new_notes = st.text_area("Notes", value=entry.notes, key=f"notes_{anime_id}")

    if st.button("Save changes"):
        try:
            entry.set_status(new_status)
            progress = int(new_progress)
            if new_status == "completed" and entry.anime.episodes is not None:
                progress = entry.anime.episodes
            entry.set_progress(progress)
            entry.set_rating(int(new_rating) or None)
            entry.notes = new_notes.strip()
            db.save_entry(user.user_id, entry)
            st.session_state["flash"] = "Changes saved."
            st.rerun()
        except ValueError as error:
            st.error(str(error))

    st.subheader("Remove")
    confirm = st.checkbox("Tick to confirm removal", key=f"confirm_{anime_id}")
    if st.button("Remove from watchlist"):
        if not confirm:
            st.warning("Tick the confirmation box first.")
        else:
            db.remove_from_watchlist(user.user_id, anime_id)
            st.session_state["flash"] = f"Removed {titles[anime_id]}."
            st.rerun()