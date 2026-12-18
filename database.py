import sqlite3

from models import Anime, Watchlist, WatchlistEntry, VALID_STATUSES


class AnimeDatabase:
    """Handles the SQLite database: creating tables, loading anime, users, and watchlist entries."""

    def __init__(self, db_path="data/anime_tracker.db"):
        self.db_path = db_path

    def _connect(self):
        conn = sqlite3.connect(self.db_path)
        conn.execute("PRAGMA foreign_keys = ON")
        return conn

    def create_tables(self):
        conn = self._connect()
        try:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS users (
                    user_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    username TEXT NOT NULL UNIQUE,
                    password_hash TEXT NOT NULL,
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                )
            """)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS anime (
                    anime_id INTEGER PRIMARY KEY,
                    title TEXT NOT NULL,
                    anime_type TEXT,
                    release_year INTEGER,
                    rating REAL,
                    episodes INTEGER,
                    genres TEXT,
                    image_url TEXT
                )
            """)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS watchlist (
                    entry_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL,
                    anime_id INTEGER NOT NULL,
                    status TEXT NOT NULL DEFAULT 'plan to watch',
                    episodes_watched INTEGER NOT NULL DEFAULT 0,
                    personal_rating INTEGER,
                    notes TEXT DEFAULT '',
                    FOREIGN KEY (user_id) REFERENCES users (user_id),
                    FOREIGN KEY (anime_id) REFERENCES anime (anime_id),
                    UNIQUE (user_id, anime_id)
                )
            """)
            conn.commit()
        finally:
            conn.close()

    def count_anime(self):
        conn = self._connect()
        try:
            row = conn.execute("SELECT COUNT(*) FROM anime").fetchone()
            return row[0]
        finally:
            conn.close()

    def load_anime(self, df):
        """Insert cleaned anime from a DataFrame. Skips if already loaded."""
        if self.count_anime() > 0:
            return 0

        rows = []
        for r in df.itertuples(index=False):
            anime = Anime(r.anime_id, r.title, r.type, r.release_year,
                          r.rating, r.episodes, r.genres, r.image_url)
            rows.append((anime.anime_id, anime.title, anime.anime_type,
                         anime.release_year, anime.rating, anime.episodes,
                         anime.genres, anime.image_url))

        conn = self._connect()
        try:
            conn.executemany(
                "INSERT OR IGNORE INTO anime "
                "(anime_id, title, anime_type, release_year, rating, episodes, genres, image_url) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                rows,
            )
            conn.commit()
        finally:
            conn.close()
        return len(rows)

    def add_user(self, username, password_hash):
        """Insert a new user and return the new user's id."""
        conn = self._connect()
        try:
            cursor = conn.execute(
                "INSERT INTO users (username, password_hash) VALUES (?, ?)",
                (username, password_hash),
            )
            conn.commit()
            return cursor.lastrowid
        except sqlite3.IntegrityError:
            raise ValueError("That username is already taken.")
        finally:
            conn.close()

    def get_user_by_username(self, username):
        """Return (user_id, username, password_hash), or None if not found."""
        conn = self._connect()
        try:
            return conn.execute(
                "SELECT user_id, username, password_hash FROM users WHERE username = ?",
                (username,),
            ).fetchone()
        finally:
            conn.close()

    def get_anime(self, anime_id):
        """Return one Anime object, or None if the id does not exist."""
        conn = self._connect()
        try:
            row = conn.execute(
                "SELECT anime_id, title, anime_type, release_year, rating, "
                "episodes, genres, image_url FROM anime WHERE anime_id = ?",
                (anime_id,),
            ).fetchone()
            if row is None:
                return None
            return Anime(*row)
        finally:
            conn.close()

   
    def add_to_watchlist(self, user_id, anime_id, status="plan to watch"):
        if status not in VALID_STATUSES:
            raise ValueError("Status must be one of: " + ", ".join(VALID_STATUSES))

        
        watched = 0
        anime = self.get_anime(anime_id)
        if status == "completed" and anime is not None and anime.episodes is not None:
            watched = anime.episodes

        conn = self._connect()
        try:
            conn.execute(
                "INSERT INTO watchlist (user_id, anime_id, status, episodes_watched) "
                "VALUES (?, ?, ?, ?)",
                (user_id, anime_id, status, watched),
            )
            conn.commit()
        except sqlite3.IntegrityError:
            raise ValueError("Already in your watchlist, or that anime/user does not exist.")
        finally:
            conn.close()

   
    def get_watchlist(self, user):
        """Return a Watchlist object holding all of this user's entries."""
        watchlist = Watchlist(user)
        conn = self._connect()
        try:
            rows = conn.execute(
                "SELECT a.anime_id, a.title, a.anime_type, a.release_year, a.rating, "
                "a.episodes, a.genres, a.image_url, "
                "w.status, w.episodes_watched, w.personal_rating, w.notes "
                "FROM watchlist w JOIN anime a ON w.anime_id = a.anime_id "
                "WHERE w.user_id = ? ORDER BY a.title",
                (user.user_id,),
            ).fetchall()
        finally:
            conn.close()

        for (aid, title, atype, year, rating, eps, genres, img,
             status, watched, my_rating, notes) in rows:
            anime = Anime(aid, title, atype, year, rating, eps, genres, img)
            watchlist.entries[aid] = WatchlistEntry(
                anime, status, watched, my_rating, notes or "")
        return watchlist

   
    def save_entry(self, user_id, entry):
        """Save a changed WatchlistEntry back to the database."""
        conn = self._connect()
        try:
            cursor = conn.execute(
                "UPDATE watchlist SET status = ?, episodes_watched = ?, "
                "personal_rating = ?, notes = ? "
                "WHERE user_id = ? AND anime_id = ?",
                (entry.status, entry.episodes_watched, entry.personal_rating,
                 entry.notes, user_id, entry.anime.anime_id),
            )
            conn.commit()
            if cursor.rowcount == 0:
                raise ValueError("That anime is not in your watchlist.")
        finally:
            conn.close()

  
    def remove_from_watchlist(self, user_id, anime_id):
        conn = self._connect()
        try:
            cursor = conn.execute(
                "DELETE FROM watchlist WHERE user_id = ? AND anime_id = ?",
                (user_id, anime_id),
            )
            conn.commit()
            if cursor.rowcount == 0:
                raise ValueError("That anime is not in your watchlist.")
        finally:
            conn.close()

    def search_anime(self, text="", genre=None, min_rating=None, year_from=None, year_to=None, limit=50):
        """Return a list of Anime objects matching the filters."""
        sql = ("SELECT anime_id, title, anime_type, release_year, rating, "
               "episodes, genres, image_url FROM anime WHERE 1 = 1")
        params = []

        if text:
            sql += " AND title LIKE ?"
            params.append(f"%{text}%")
        if genre:
            sql += " AND genres LIKE ?"
            params.append(f"%{genre}%")
        if min_rating:
            sql += " AND rating >= ?"
            params.append(min_rating)
        if year_from is not None and year_to is not None:
            sql += " AND release_year BETWEEN ? AND ?"
            params.extend([year_from, year_to])

        sql += " ORDER BY rating DESC LIMIT ?"
        params.append(limit)

        conn = self._connect()
        try:
            rows = conn.execute(sql, params).fetchall()
        finally:
            conn.close()
        return [Anime(*row) for row in rows]

    def get_genres(self):
        """Return a sorted list of every genre in the database."""
        conn = self._connect()
        try:
            rows = conn.execute("SELECT DISTINCT genres FROM anime").fetchall()
        finally:
            conn.close()
        genres = set()
        for (genre_text,) in rows:
            for g in (genre_text or "").split(","):
                g = g.strip()
                if g and g != "Unknown":
                    genres.add(g)
        return sorted(genres)

    def get_year_range(self):
        """Return (earliest_year, latest_year) in the database."""
        conn = self._connect()
        try:
            return conn.execute(
                "SELECT MIN(release_year), MAX(release_year) FROM anime"
            ).fetchone()
        finally:
            conn.close()

if __name__ == "__main__":
    from data_loader import load_raw_data, clean_data

    db = AnimeDatabase()
    db.create_tables()
    cleaned = clean_data(load_raw_data("data/animes.csv"))
    added = db.load_anime(cleaned)
    print("Rows added:", added)
    print("Anime in database:", db.count_anime())