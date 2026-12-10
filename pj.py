import json
import os
import time
from abc import ABC, abstractmethod
from collections import deque
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import pandas as pd
import requests
from bs4 import BeautifulSoup
from tabulate import tabulate

BASE_DIR = Path(__file__).resolve().parent
MUSIC_DATA_FILE = BASE_DIR / "dataset.csv"

GEMINI_MODEL = os.environ.get("GEMINI_MODEL", "gemini-2.5-flash")
GEMINI_API_BASE = "https://generativelanguage.googleapis.com/v1beta/models"

GENRE_LIST: List[str] = [
    "Action", "Comedy", "Drama", "Horror", "Crime", "Romance", "Thriller",
    "Adventure", "Sci-Fi", "Fantasy", "Musical", "Documentary", "Mystery",
    "Animation", "Family", "War", "Western", "Sport", "Biography",
]

GENRE_LOOKUP: Dict[str, str] = {g.lower(): g for g in GENRE_LIST}
EMOTION_TO_IMDB_GENRE_MAP: Dict[str, str] = {g: g.lower() for g in GENRE_LIST}

EMOTION_TO_MUSIC_GENRE_MAP: Dict[str, str] = {
    "Action": "rock",
    "Comedy": "pop",
    "Drama": "blues",
    "Horror": "metal",
    "Crime": "hip-hop",
    "Romance": "jazz",
    "Thriller": "electronic",
    "Adventure": "folk",
    "Sci-Fi": "ambient",
    "Fantasy": "classical",
    "Musical": "soundtrack",
    "Documentary": "soundtrack",
    "Mystery": "experimental",
    "Animation": "kids",
    "Family": "pop",
    "War": "classical",
    "Western": "country",
    "Sport": "rap",
    "Biography": "soundtrack",
}

SYSTEM_PROMPT = (
    "You are a professional mood and media analyst. The user will describe how they feel "
    "or what kind of vibe they want. Analyze their message and output one or more genres "
    f"from this list: {', '.join(GENRE_LIST)}. If multiple genres fit, return several (e.g. ['Action','Drama']). "
    "Return result as a JSON array of strings."
)


def parse_manual_genres(raw_input: str) -> List[str]:
    """Parse comma-separated genre input case-insensitively (e.g. 'sci-fi' -> 'Sci-Fi')."""
    parsed: List[str] = []
    for token in raw_input.split(","):
        canonical = GENRE_LOOKUP.get(token.strip().lower())
        if canonical and canonical not in parsed:
            parsed.append(canonical)
    return parsed


class MediaRecommender(ABC):
    """
    [OOP] Abstract base class defining a common interface (get_recommendations)
    that all child classes (MovieRecommender, MusicRecommender) must implement.
    Demonstrates Abstraction and serves as the base for Inheritance.
    """

    def __init__(self, name: str) -> None:
        self.name = name

    @abstractmethod
    def get_recommendations(self, genres: List[str]):
        """Return recommendations for the given list of genres."""


class MovieRecommender(MediaRecommender):
    """
    [OOP] Inherits from MediaRecommender and provides IMDb-based movie recommendations.
    """

    def __init__(self) -> None:
        super().__init__("Movie Recommendation Task")

    def get_recommendations(self, genres: List[str]) -> List[str]:
        """Fetch popular feature film titles from IMDb matching the given genres."""
        all_movies: List[str] = []
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
            "Accept-Language": "en-US,en;q=0.9",
        }
        for genre in genres:
            imdb_genre = EMOTION_TO_IMDB_GENRE_MAP.get(genre)
            if not imdb_genre:
                continue

            url = f"https://www.imdb.com/search/title/?title_type=feature&genres={imdb_genre}"
            try:
                res = requests.get(url, headers=headers, timeout=10)
                res.raise_for_status()
                soup = BeautifulSoup(res.text, "lxml")

                titles: List[str] = []
                for link in soup.select(".ipc-title-link-wrapper"):
                    tag = link.find("h3", class_="ipc-title__text")
                    if tag:
                        title_text = tag.get_text(strip=True).split(".", 1)[-1].strip()
                        titles.append(title_text)

                for title in titles[:5]:
                    if title and title not in all_movies:
                        all_movies.append(title)
            except requests.RequestException as exc:
                print(f"[ERROR] IMDb request failed for '{genre}': {exc}")
            except Exception as exc:
                print(f"[ERROR] IMDb parse error for '{genre}': {exc}")

        return all_movies[:10]


class MusicRecommender(MediaRecommender):
    """
    [OOP] Inherits from MediaRecommender and queries the local music dataset.
    """

    def __init__(self, dataframe: pd.DataFrame) -> None:
        super().__init__("Music Recommendation Task")
        self.dataframe = dataframe

    def get_recommendations(self, genres: List[str]) -> List[Tuple[str, str, str]]:
        """Sample up to 10 tracks from the dataset matching the mapped music genres."""
        try:
            music_genres: List[str] = []
            for genre in genres:
                csv_genre = EMOTION_TO_MUSIC_GENRE_MAP.get(genre)
                if csv_genre and csv_genre not in music_genres:
                    music_genres.append(csv_genre)

            if not music_genres:
                return [("No valid music genres found", "N/A", "N/A")]

            filtered_df = self.dataframe[self.dataframe["track_genre"].isin(music_genres)]
            if filtered_df.empty:
                return [("No songs found in dataset for these genres", "N/A", "N/A")]

            sample_size = min(len(filtered_df), 10)
            random_songs = filtered_df.sample(n=sample_size)
            return [
                (str(row["track_name"]), str(row["artists"]), str(row["album_name"]))
                for _, row in random_songs.iterrows()
            ]
        except Exception as exc:
            print(f"[ERROR] Error reading music dataset: {exc}")
            return [("Error", str(exc), "N/A")]


class SimpleFCFSScheduler:
    """
    [OS] Simulates a First-Come, First-Served (FCFS) CPU Scheduler using a FIFO deque.
    Tasks are added to the queue and executed in the exact order they were received.
    """

    def __init__(self, delay_seconds: float = 0.5) -> None:
        self.task_queue: deque = deque()
        self.delay_seconds = delay_seconds

    def add_task(self, task_object: MediaRecommender, genres: List[str]) -> None:
        """Add a recommendation job to the FIFO task queue."""
        job_type = "movie" if isinstance(task_object, MovieRecommender) else "music"
        self.task_queue.append({
            "task": task_object,
            "genres": genres,
            "type": job_type,
        })
        print(f"[OS] > Job '{task_object.name}' added to scheduler queue.")

    def run_and_get_results(self) -> Dict[str, Optional[list]]:
        """Process all queued jobs in FCFS order."""
        all_results: Dict[str, Optional[list]] = {"movie": None, "music": None}
        print("\n" + "─" * 30)
        print("🤖 [OS SIMULATION: FCFS SCHEDULER]")
        print(f"   Processing {len(self.task_queue)} job(s) in FCFS order...")

        while self.task_queue:
            current_job = self.task_queue.popleft()
            task: MediaRecommender = current_job["task"]

            print(f"\n[OS] > Executing job: '{task.name}'...")
            if self.delay_seconds > 0:
                time.sleep(self.delay_seconds)

            results = task.get_recommendations(current_job["genres"])
            print(f"[OS] > Job '{task.name}' FINISHED.")
            all_results[current_job["type"]] = results

        print("🤖 [OS SIMULATION COMPLETE]")
        print("─" * 30 + "\n")
        return all_results


class VibeRecommenderApp:
    """
    [OOP] Encapsulates the application state, dataset, recommenders, and genre graph.
    """

    def __init__(self, data_file: Path = MUSIC_DATA_FILE) -> None:
        self.data_file = data_file
        self.api_key = os.environ.get("GEMINI_API_KEY")
        self.music_dataframe = self._load_dataset()
        self.movie_recommender = MovieRecommender()
        self.music_recommender = (
            MusicRecommender(self.music_dataframe)
            if self.music_dataframe is not None
            else None
        )
        self.genre_graph = self._build_genre_graph()

    def _load_dataset(self) -> Optional[pd.DataFrame]:
        """Load the music dataset into memory, keeping only required columns."""
        print("📀 Loading music dataset (this may take a moment)...")
        try:
            usecols = ["track_name", "artists", "album_name", "track_genre"]
            return pd.read_csv(self.data_file, usecols=usecols)
        except FileNotFoundError:
            print(f"🚨 FATAL ERROR: '{self.data_file}' not found!")
            print("Please make sure dataset.csv is in the same folder as pj.py.")
            return None
        except Exception as exc:
            print(f"🚨 FATAL ERROR: Could not load '{self.data_file}': {exc}")
            return None

    def _get_vibe_from_gemini(self, user_text: str) -> List[str]:
        """Call the Gemini API to map a natural-language vibe to canonical genres."""
        if not self.api_key:
            print("⚠️ GEMINI_API_KEY is not set. Use 'manual' mode or set GEMINI_API_KEY.")
            return []

        url = f"{GEMINI_API_BASE}/{GEMINI_MODEL}:generateContent?key={self.api_key}"
        payload = {
            "contents": [{"parts": [{"text": user_text}]}],
            "systemInstruction": {"parts": [{"text": SYSTEM_PROMPT}]},
            "generationConfig": {
                "responseMimeType": "application/json",
                "responseSchema": {"type": "ARRAY", "items": {"type": "STRING"}},
            },
        }
        try:
            res = requests.post(
                url,
                headers={"Content-Type": "application/json"},
                json=payload,
                timeout=15,
            )
            res.raise_for_status()
            data = res.json()
            text = (
                data.get("candidates", [{}])[0]
                .get("content", {})
                .get("parts", [{}])[0]
                .get("text", "")
            )
            raw_genres = json.loads(text) if text else []
            return [GENRE_LOOKUP[g.strip().lower()] for g in raw_genres if g.strip().lower() in GENRE_LOOKUP]
        except Exception as exc:
            print(f"[ERROR] Gemini API failed: {exc}")
            return []

    @staticmethod
    def _build_genre_graph() -> Dict[str, List[str]]:
        """
        [DS] Build an adjacency-list Graph representing relationships between genres.
        """
        graph: Dict[str, List[str]] = {
            "Action": ["Thriller", "Adventure", "Sci-Fi", "War"],
            "Comedy": ["Romance", "Family", "Animation"],
            "Drama": ["Romance", "Crime", "War", "Biography"],
            "Horror": ["Thriller", "Mystery", "Fantasy"],
            "Crime": ["Drama", "Thriller", "Mystery"],
            "Romance": ["Comedy", "Drama", "Musical"],
            "Thriller": ["Horror", "Mystery", "Crime", "Action"],
            "Adventure": ["Action", "Sci-Fi", "Fantasy", "Family"],
            "Sci-Fi": ["Action", "Adventure", "Thriller", "Fantasy"],
            "Fantasy": ["Adventure", "Sci-Fi", "Musical"],
            "Animation": ["Family", "Comedy", "Adventure"],
            "War": ["Drama", "Action", "Biography"],
            "Biography": ["Drama", "War", "Sport"],
        }
        for genre in GENRE_LIST:
            graph.setdefault(genre, [])
        return graph

    def _get_related_genres(self, genres: List[str], limit: int = 3) -> List[str]:
        """
        [DS] Perform a 1-hop traversal of the genre graph to suggest related genres.
        """
        related: List[str] = []
        seen = set(genres)
        for genre in genres:
            for neighbor in self.genre_graph.get(genre, []):
                if neighbor not in seen:
                    seen.add(neighbor)
                    related.append(neighbor)
                    if len(related) >= limit:
                        return related
        return related

    def run(self) -> None:
        """Run the interactive CLI loop."""
        print("=" * 75)
        print(" Melons Multi-Genre Movie & Music Suggester (PBL Integrated Version) ")
        print("=" * 75)

        if self.music_dataframe is None:
            return

        print("✅ Dataset loaded! Ready to find your vibe.")
        if not self.api_key:
            print("ℹ️  GEMINI_API_KEY not detected — 'manual' mode is ready to use.")
        print("Type your vibe, or type 'manual' to pick genres manually.\n")

        while True:
            user_input = input("Describe your vibe (or 'manual' / 'q' to quit): ").strip()
            if user_input.lower() == "q":
                print("👋 Goodbye! Keep your vibe rolling 🎬")
                break

            if not user_input:
                continue

            if user_input.lower() == "manual":
                print("Available genres:", ", ".join(GENRE_LIST))
                entered = input("Enter one or more genres separated by commas: ").strip()
                genres = parse_manual_genres(entered)
                if not genres:
                    print("❌ No valid genres selected. Try again.")
                    continue
                print(f"✅ Selected genres: {', '.join(genres)}")
            else:
                print("🔍 Analyzing your vibe with Gemini...")
                genres = self._get_vibe_from_gemini(user_input)
                if not genres:
                    print("⚠️ AI could not determine your vibe. Try again or use 'manual'.")
                    continue
                print(f"✅ Gemini suggests: {', '.join(genres)}")

            related_genres = self._get_related_genres(genres)
            if related_genres:
                print(f"💡 [DS-GRAPH] Based on your vibe, you might also like: {', '.join(related_genres)}")

            while True:
                choice = input("What would you like? (M=Movies, U=Music, B=Both): ").strip().lower()
                if choice in {"m", "u", "b"}:
                    break
                print("❌ Invalid input. Try again.")

            scheduler = SimpleFCFSScheduler()
            if choice in {"m", "b"}:
                scheduler.add_task(self.movie_recommender, genres)
            if choice in {"u", "b"} and self.music_recommender:
                scheduler.add_task(self.music_recommender, genres)

            results = scheduler.run_and_get_results()

            if results.get("movie") is not None:
                print(f"\n🎬 Your movie mix for: {', '.join(genres)}")
                print("═" * 70)
                movies = results["movie"]
                if movies:
                    for i, movie in enumerate(movies, 1):
                        print(f"{i}. {movie}")
                else:
                    print("🚫 No movie results found.")
                print("─" * 70)

            if results.get("music") is not None:
                print(f"\n🎧 Your music mix for: {', '.join(genres)}")
                print("═" * 70)
                print(tabulate(results["music"], headers=["Track", "Artist", "Album"], tablefmt="fancy_grid"))
                print("─" * 70)

            print("\n" + "=" * 75 + "\n")


if __name__ == "__main__":
    app = VibeRecommenderApp()
    app.run()
