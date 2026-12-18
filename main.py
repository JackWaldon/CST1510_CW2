import streamlit as st



from authentication import register_user, login_user
from data_loader import load_raw_data, clean_data
from database import AnimeDatabase
from browse import show_browse_page
from watchlist import show_watchlist_page
from dashboard import show_dashboard_page

def get_database():
    """Create the database and load the anime data the first time."""
    db = AnimeDatabase()
    db.create_tables()
    if db.count_anime() == 0:
        db.load_anime(clean_data(load_raw_data("data/animes.csv")))
    return db


def show_login_page(db):
    st.title("Anime Database and Tracker")
    login_tab, register_tab = st.tabs(["Log in", "Register"])

    with login_tab:
        username = st.text_input("Username", key="login_username")
        password = st.text_input("Password", type="password", key="login_password")
        if st.button("Log in"):
            try:
                st.session_state["user"] = login_user(db, username, password)
                st.rerun()
            except ValueError as error:
                st.error(str(error))

    with register_tab:
        new_username = st.text_input("Choose a username", key="register_username")
        new_password = st.text_input("Choose a password (8+ characters)",
                                     type="password", key="register_password")
        if st.button("Create account"):
            try:
                register_user(db, new_username, new_password)
                st.success("Account created. You can now log in.")
            except ValueError as error:
                st.error(str(error))


def show_app(db, user):
    st.sidebar.write(f"Logged in as **{user.username}**")
    page = st.sidebar.radio("Go to", ["Browse", "Watchlist", "Dashboard"])
    if st.sidebar.button("Log out"):
        del st.session_state["user"]
        st.rerun()

    if page == "Browse":
        show_browse_page(db, user)
    elif page == "Watchlist":
        show_watchlist_page(db, user)
    else:
        show_dashboard_page(db, user)


def main():
    st.set_page_config(page_title="Anime Tracker")
    db = get_database()

    user = st.session_state.get("user")
    if user is None:
        show_login_page(db)
    else:
        show_app(db, user)


main()