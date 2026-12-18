import math
from collections import Counter


def _none_if_nan(value):
    """Return None if value is missing (None or NaN), otherwise the value."""
    if value is None:
        return None
    if isinstance(value, float) and math.isnan(value):
        return None
    return value


class Anime:
    """Represents one anime entry in the catalogue."""

    def __init__(self, anime_id, title, anime_type, release_year,
                 rating, episodes, genres, image_url=None):
        self.anime_id = anime_id
        self.title = title
        self.anime_type = anime_type
        self.release_year = _none_if_nan(release_year)
        self.rating = _none_if_nan(rating)
        self.episodes = _none_if_nan(episodes)
        self.genres = genres
        self.image_url = image_url

       
        if self.release_year is not None:
            self.release_year = int(self.release_year)
        if self.episodes is not None:
            self.episodes = int(self.episodes)

    def genre_list(self):
        """Return the genres as a list, e.g. ['Action', 'Comedy']."""
        if not self.genres:
            return []
        return [g.strip() for g in self.genres.split(",")]

    def has_genre(self, genre):
        """Return True if the anime has this genre (ignoring capitals)."""
        wanted = genre.lower()
        return wanted in [g.lower() for g in self.genre_list()]

    def display_rating(self):
        """Return the rating as text, or 'N/A' if there isn't one."""
        if self.rating is None:
            return "N/A"
        return f"{self.rating:.2f}"

    def __str__(self):
        year = self.release_year if self.release_year is not None else "Unknown year"
        return f"{self.title} ({year})"

class User:
    """Represents one registered user of the application."""

    def __init__(self, user_id, username, password_hash=None):
        username = username.strip()

        if len(username) < 3 or len(username) > 20:
            raise ValueError("Username must be 3 to 20 characters long.")
        if not username.replace("_", "").isalnum():
            raise ValueError("Username may only contain letters, numbers and underscores.")

        self.user_id = user_id
        self.username = username
        self.password_hash = password_hash

    def __str__(self):
        return f"User: {self.username}"

VALID_STATUSES = ["watching", "completed", "on hold", "dropped", "plan to watch"]


class WatchlistEntry:
    """One anime as tracked by one user."""

    def __init__(self, anime, status="plan to watch", episodes_watched=0,
                 personal_rating=None, notes=""):
        self.anime = anime
        self.set_status(status)
        self.set_progress(episodes_watched)
        self.set_rating(personal_rating)
        self.notes = notes

    def set_status(self, status):
        status = status.strip().lower()
        if status not in VALID_STATUSES:
            raise ValueError("Status must be one of: " + ", ".join(VALID_STATUSES))
        self.status = status

    def set_progress(self, episodes_watched):
        if not isinstance(episodes_watched, int):
            raise ValueError("Episodes watched must be a whole number.")
        if episodes_watched < 0:
            raise ValueError("Episodes watched cannot be negative.")
        total = self.anime.episodes
        if total is not None and episodes_watched > total:
            raise ValueError(f"Episodes watched cannot be more than {total}.")
        self.episodes_watched = episodes_watched

    def set_rating(self, rating):
        if rating is None:
            self.personal_rating = None
            return
        if not isinstance(rating, int) or rating < 1 or rating > 10:
            raise ValueError("Rating must be a whole number from 1 to 10.")
        self.personal_rating = rating

    def progress_percent(self):
        total = self.anime.episodes
        if total is None:
            return None
        return round(100 * self.episodes_watched / total)


class Watchlist:
    """One user's collection of watchlist entries."""

    def __init__(self, user):
        self.user = user
        self.entries = {}  

    def add(self, anime, status="plan to watch"):
        if anime.anime_id in self.entries:
            raise ValueError(f"{anime.title} is already in your watchlist.")
        entry = WatchlistEntry(anime, status)
        self.entries[anime.anime_id] = entry
        return entry

    def remove(self, anime_id):
        if anime_id not in self.entries:
            raise ValueError("That anime is not in your watchlist.")
        del self.entries[anime_id]

    def get(self, anime_id):
        return self.entries.get(anime_id)

    def get_by_status(self, status):
        return [e for e in self.entries.values() if e.status == status]

    def __len__(self):
        return len(self.entries)

class Statistics:
    """Calculates viewing statistics for one user's watchlist."""

    def __init__(self, watchlist):
        self.watchlist = watchlist

    def count_by_status(self):
        counts = {status: 0 for status in VALID_STATUSES}
        for entry in self.watchlist.entries.values():
            counts[entry.status] += 1
        return counts

    def average_rating(self):
        ratings = [e.personal_rating for e in self.watchlist.entries.values()
                   if e.personal_rating is not None]
        if not ratings:
            return None
        return round(sum(ratings) / len(ratings), 2)

    def favourite_genres(self, top_n=5):
        genre_counter = Counter()
        for entry in self.watchlist.entries.values():
            for genre in entry.anime.genre_list():
                if genre != "Unknown":
                    genre_counter[genre] += 1
        return genre_counter.most_common(top_n)

    def total_episodes_watched(self):
        return sum(e.episodes_watched for e in self.watchlist.entries.values())





if __name__ == "__main__":
    a = Anime(1, "Cowboy Bebop", "TV", 1998.0, 8.75, 26, "Action, Sci-Fi")
    print(a)
    print(a.genre_list())
    print(a.has_genre("action"))
    print(a.display_rating())

    b = Anime(2, "Mystery Show", "TV", float("nan"), float("nan"), None, "Unknown")
    print(b)
    print(b.display_rating())

    u = User(1, "jack_w")
    print(u)

    try:
        User(2, "a b!")
    except ValueError as error:
        print("Rejected:", error)

        bebop = Anime(1, "Cowboy Bebop", "TV", 1998.0, 8.75, 26, "Action, Sci-Fi")
    entry = WatchlistEntry(bebop)
    print(entry.status, entry.episodes_watched)

    entry.set_status("Watching")
    entry.set_progress(13)
    entry.set_rating(9)
    print(entry.status, entry.progress_percent())

    try:
        entry.set_progress(100)
    except ValueError as error:
        print("Rejected:", error)
        wl = Watchlist(u)
    wl.add(bebop, "watching")
    print(len(wl))

    try:
        wl.add(bebop)
    except ValueError as error:
        print("Rejected:", error)

    print([str(e.anime) for e in wl.get_by_status("watching")])
    wl.remove(1)
    print(len(wl))

    wl2 = Watchlist(u)
    e1 = wl2.add(bebop, "completed")
    e1.set_progress(26)
    e1.set_rating(9)

    trigun = Anime(3, "Trigun", "TV", 1998.0, 8.2, 26, "Action, Sci-Fi, Comedy")
    e2 = wl2.add(trigun, "watching")
    e2.set_progress(10)
    e2.set_rating(7)

    wl2.add(b)

    stats = Statistics(wl2)
    print(stats.count_by_status())
    print(stats.average_rating())
    print(stats.favourite_genres(2))
    print(stats.total_episodes_watched())