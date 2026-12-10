import unittest
from pathlib import Path
from unittest.mock import MagicMock

import pandas as pd

import sys
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from pj import (
    MediaRecommender,
    MusicRecommender,
    SimpleFCFSScheduler,
    VibeRecommenderApp,
    parse_manual_genres,
)


class TestGenreParsing(unittest.TestCase):
    def test_case_insensitive_and_hyphenated_genres(self):
        self.assertEqual(parse_manual_genres("sci-fi, action, DRAMA"), ["Sci-Fi", "Action", "Drama"])

    def test_deduplicates_and_ignores_invalid(self):
        self.assertEqual(parse_manual_genres("Action, action, unknown, Comedy"), ["Action", "Comedy"])


class TestOOPAbstraction(unittest.TestCase):
    def test_media_recommender_is_abstract(self):
        with self.assertRaises(TypeError):
            MediaRecommender("Base")


class TestMusicRecommender(unittest.TestCase):
    def setUp(self):
        self.df = pd.DataFrame([
            {"track_name": "Song A", "artists": "Artist 1", "album_name": "Album 1", "track_genre": "rock"},
            {"track_name": "Song B", "artists": "Artist 2", "album_name": "Album 2", "track_genre": "pop"},
        ])
        self.recommender = MusicRecommender(self.df)

    def test_returns_matching_tracks(self):
        results = self.recommender.get_recommendations(["Action"])
        self.assertEqual(results, [("Song A", "Artist 1", "Album 1")])

    def test_handles_unmapped_genre(self):
        results = self.recommender.get_recommendations(["NonExistent"])
        self.assertEqual(results[0][0], "No valid music genres found")


class TestFCFSScheduler(unittest.TestCase):
    def test_executes_tasks_in_fifo_order(self):
        execution_order = []

        class DummyRecommender(MediaRecommender):
            def __init__(self, name, label):
                super().__init__(name)
                self.label = label

            def get_recommendations(self, genres):
                execution_order.append(self.label)
                return [self.label]

        scheduler = SimpleFCFSScheduler(delay_seconds=0)
        scheduler.add_task(DummyRecommender("First", "first"), ["Action"])
        scheduler.add_task(DummyRecommender("Second", "second"), ["Drama"])
        scheduler.run_and_get_results()

        self.assertEqual(execution_order, ["first", "second"])


class TestGenreGraph(unittest.TestCase):
    def test_related_genres_excludes_input(self):
        app = VibeRecommenderApp.__new__(VibeRecommenderApp)
        app.genre_graph = VibeRecommenderApp._build_genre_graph()
        related = app._get_related_genres(["Action"], limit=3)
        self.assertEqual(len(related), 3)
        self.assertNotIn("Action", related)
        for genre in related:
            self.assertIn(genre, app.genre_graph["Action"])


if __name__ == "__main__":
    unittest.main()
