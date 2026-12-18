import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

import pandas as pd

from authentication import hash_password, verify_password, register_user, login_user
from data_loader import clean_data
from database import AnimeDatabase
from models import Anime, User, WatchlistEntry, Watchlist, Statistics

def make_test_anime():
    """A tiny anime table, with one row that has missing values."""
    return pd.DataFrame([
        {"anime_id": 1, "title": "Test Show One", "type": "TV",
         "release_year": 2000.0, "rating": 8.0, "episodes": 12,
         "genres": "Action, Comedy", "image_url": "none"},
        {"anime_id": 2, "title": "Mystery Show", "type": "TV",
         "release_year": float("nan"), "rating": float("nan"),
         "episodes": float("nan"), "genres": "Unknown", "image_url": "none"},
    ])


class DatabaseTestCase(unittest.TestCase):
    """Base class: gives every test its own fresh temporary database."""

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)
        db_path = str(Path(self.temp_dir.name) / "test.db")
        self.db = AnimeDatabase(db_path)
        self.db.create_tables()
        self.db.load_anime(make_test_anime())


class TestAuthentication(DatabaseTestCase):

    def test_register_creates_user(self):
        user = register_user(self.db, "test_user", "password123")
        self.assertEqual(user.username, "test_user")
        self.assertIsNotNone(user.user_id)

    def test_password_is_stored_hashed(self):
        register_user(self.db, "test_user", "password123")
        row = self.db.get_user_by_username("test_user")
        stored_hash = row[2]
        self.assertNotEqual(stored_hash, "password123")
        self.assertTrue(stored_hash.startswith("$2b$"))

    def test_same_password_gives_different_hashes(self):
        first = hash_password("password123")
        second = hash_password("password123")
        self.assertNotEqual(first, second)
        self.assertTrue(verify_password("password123", first))
        self.assertTrue(verify_password("password123", second))

    def test_login_success(self):
        registered = register_user(self.db, "test_user", "password123")
        logged_in = login_user(self.db, "test_user", "password123")
        self.assertEqual(logged_in.user_id, registered.user_id)

    def test_login_wrong_password_fails(self):
        register_user(self.db, "test_user", "password123")
        with self.assertRaises(ValueError) as context:
            login_user(self.db, "test_user", "wrongpassword")
        self.assertIn("Invalid", str(context.exception))

    def test_login_unknown_user_fails(self):
        with self.assertRaises(ValueError):
            login_user(self.db, "nobody_here", "password123")

    def test_duplicate_username_rejected(self):
        register_user(self.db, "test_user", "password123")
        with self.assertRaises(ValueError):
            register_user(self.db, "test_user", "different456")
class TestWatchlistDatabase(DatabaseTestCase):

    def setUp(self):
        super().setUp()
        alice_id = self.db.add_user("alice_test", "fake-hash")
        bob_id = self.db.add_user("bob_test", "fake-hash")
        self.alice = User(alice_id, "alice_test")
        self.bob = User(bob_id, "bob_test")

    def test_add_to_watchlist(self):
        self.db.add_to_watchlist(self.alice.user_id, 1, "watching")
        watchlist = self.db.get_watchlist(self.alice)
        self.assertEqual(len(watchlist), 1)
        entry = watchlist.get(1)
        self.assertEqual(entry.status, "watching")
        self.assertEqual(entry.episodes_watched, 0)

    def test_add_duplicate_rejected(self):
        self.db.add_to_watchlist(self.alice.user_id, 1)
        with self.assertRaises(ValueError):
            self.db.add_to_watchlist(self.alice.user_id, 1)

    def test_add_invalid_status_rejected(self):
        with self.assertRaises(ValueError):
            self.db.add_to_watchlist(self.alice.user_id, 1, "banana")

    def test_add_unknown_anime_rejected(self):
        with self.assertRaises(ValueError):
            self.db.add_to_watchlist(self.alice.user_id, 999)

    def test_completed_sets_full_progress(self):
        self.db.add_to_watchlist(self.alice.user_id, 1, "completed")
        entry = self.db.get_watchlist(self.alice).get(1)
        self.assertEqual(entry.episodes_watched, 12)

    def test_completed_with_unknown_episode_total(self):
        self.db.add_to_watchlist(self.alice.user_id, 2, "completed")
        entry = self.db.get_watchlist(self.alice).get(2)
        self.assertEqual(entry.episodes_watched, 0)

    def test_update_progress_and_rating(self):
        self.db.add_to_watchlist(self.alice.user_id, 1, "watching")
        entry = self.db.get_watchlist(self.alice).get(1)
        entry.set_progress(5)
        entry.set_rating(9)
        self.db.save_entry(self.alice.user_id, entry)

        reloaded = self.db.get_watchlist(self.alice).get(1)
        self.assertEqual(reloaded.episodes_watched, 5)
        self.assertEqual(reloaded.personal_rating, 9)

    def test_progress_above_total_rejected(self):
        self.db.add_to_watchlist(self.alice.user_id, 1)
        entry = self.db.get_watchlist(self.alice).get(1)
        with self.assertRaises(ValueError):
            entry.set_progress(13)
        self.assertEqual(entry.episodes_watched, 0)

    def test_remove_from_watchlist(self):
        self.db.add_to_watchlist(self.alice.user_id, 1)
        self.db.remove_from_watchlist(self.alice.user_id, 1)
        self.assertEqual(len(self.db.get_watchlist(self.alice)), 0)

    def test_remove_missing_entry_raises(self):
        with self.assertRaises(ValueError):
            self.db.remove_from_watchlist(self.alice.user_id, 1)

    def test_watchlists_are_separate(self):
        self.db.add_to_watchlist(self.alice.user_id, 1, "watching")
        self.assertEqual(len(self.db.get_watchlist(self.alice)), 1)
        self.assertEqual(len(self.db.get_watchlist(self.bob)), 0)


class TestDatabase(DatabaseTestCase):

    def test_anime_only_loaded_once(self):
        added_again = self.db.load_anime(make_test_anime())
        self.assertEqual(added_again, 0)
        self.assertEqual(self.db.count_anime(), 2)

    def test_missing_values_stored_as_null(self):
        anime = self.db.get_anime(2)
        self.assertIsNone(anime.release_year)
        self.assertIsNone(anime.rating)
        self.assertIsNone(anime.episodes)

    def test_search_by_title(self):
        results = self.db.search_anime(text="test show")
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0].anime_id, 1)

    def test_search_text_cannot_inject_sql(self):
        results = self.db.search_anime(text="'; DROP TABLE anime; --")
        self.assertEqual(results, [])
        self.assertEqual(self.db.count_anime(), 2)


class TestModelsAndData(unittest.TestCase):

    def test_missing_values_become_none(self):
        anime = Anime(1, "X", "TV", float("nan"), float("nan"),
                      float("nan"), "Unknown")
        self.assertIsNone(anime.release_year)
        self.assertIsNone(anime.rating)
        self.assertIsNone(anime.episodes)
        self.assertEqual(anime.display_rating(), "N/A")

    def test_invalid_usernames_rejected(self):
        with self.assertRaises(ValueError):
            User(None, "ab")
        with self.assertRaises(ValueError):
            User(None, "a b!")

    def test_invalid_entry_status_rejected(self):
        anime = Anime(1, "X", "TV", 2000, 8.0, 12, "Action")
        with self.assertRaises(ValueError):
            WatchlistEntry(anime, "banana")

    def test_personal_rating_out_of_range_rejected(self):
        anime = Anime(1, "X", "TV", 2000, 8.0, 12, "Action")
        entry = WatchlistEntry(anime)
        with self.assertRaises(ValueError):
            entry.set_rating(11)

    def test_clean_data_handles_bad_values(self):
        raw = pd.DataFrame([
            {"animeID": 1, "title": " Bad Data Show ", "type": "TV",
             "year": "?", "score": "?", "episodes": 0,
             "genres": "['Action', 'Comedy']", "image_url": "x"},
            {"animeID": 2, "title": "Good Show", "type": "TV",
             "year": "1999", "score": "8.5", "episodes": 24,
             "genres": "[]", "image_url": "x"},
            {"animeID": 3, "title": "Silly Score", "type": "TV",
             "year": "2005", "score": "15", "episodes": 12,
             "genres": "['Drama']", "image_url": "x"},
        ])
        clean = clean_data(raw)

        bad = clean.iloc[0]
        self.assertTrue(pd.isna(bad["release_year"]))
        self.assertTrue(pd.isna(bad["rating"]))
        self.assertTrue(pd.isna(bad["episodes"]))
        self.assertEqual(bad["genres"], "Action, Comedy")
        self.assertEqual(bad["title"], "Bad Data Show")

        good = clean.iloc[1]
        self.assertEqual(good["release_year"], 1999)
        self.assertEqual(good["genres"], "Unknown")

        self.assertTrue(pd.isna(clean.iloc[2]["rating"]))

    def test_statistics_with_empty_watchlist(self):
        stats = Statistics(Watchlist(User(1, "stats_user")))
        self.assertIsNone(stats.average_rating())
        self.assertEqual(stats.count_by_status()["completed"], 0)
        self.assertEqual(stats.favourite_genres(), [])


class TestWithMocks(unittest.TestCase):

    def test_register_stores_hash_not_password(self):
        fake_db = Mock()
        fake_db.add_user.return_value = 42

        user = register_user(fake_db, "mock_user", "password123")

        fake_db.add_user.assert_called_once()
        username_arg, hash_arg = fake_db.add_user.call_args[0]
        self.assertEqual(username_arg, "mock_user")
        self.assertNotEqual(hash_arg, "password123")
        self.assertEqual(user.user_id, 42)

    def test_short_password_never_reaches_database(self):
        fake_db = Mock()
        with self.assertRaises(ValueError):
            register_user(fake_db, "mock_user", "short")
        fake_db.add_user.assert_not_called()

    def test_login_fails_when_password_check_fails(self):
        fake_db = Mock()
        fake_db.get_user_by_username.return_value = (1, "mock_user", "any-hash")
        with patch("authentication.verify_password", return_value=False):
            with self.assertRaises(ValueError):
                login_user(fake_db, "mock_user", "password123")

if __name__ == "__main__":
    unittest.main()