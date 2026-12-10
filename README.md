# 🤖 AI-Integrated Media Recommender

A Python-based command-line tool that recommends movies and music based on a user's described vibe or mood. It uses the Google Gemini API to interpret natural language input, scrapes IMDb for movie suggestions, and queries a local song dataset (`dataset.csv`) for music tracks.

This project also demonstrates core computer science concepts from **Object-Oriented Programming (OOP)**, **Operating Systems (OS)**, and **Data Structures (DS)**.

---

## 🌟 Core Features

- 🎭 **AI Vibe Analysis:** Uses the Google Gemini API (`gemini-2.5-flash` by default, configurable via `GEMINI_MODEL`) to translate a user's vibe into canonical genres (e.g., `["Drama", "Biography"]`).
- 🎬 **Movie Recommendations:** Scrapes IMDb for feature films matching the suggested genres.
- 🎧 **Music Recommendations:** Searches `dataset.csv` for tracks matching the mapped music genres.
- 💻 **Manual Mode:** Allows bypassing the AI to enter genres directly (case-insensitive, including hyphenated genres like `Sci-Fi`).

---

## 🧠 Academic Concepts Demonstrated

### 🧩 Object-Oriented Programming (OOP)
- **Abstraction & Inheritance:** `MediaRecommender` (`abc.ABC`) defines the abstract `get_recommendations` interface implemented by `MovieRecommender` and `MusicRecommender`.
- **Polymorphism:** Both subclasses override `get_recommendations` with their own data-fetching logic.
- **Encapsulation:** `VibeRecommenderApp` encapsulates application state, dataset loading, and the genre graph.

### ⚙️ Operating Systems (OS) Simulation
- **FCFS CPU Scheduling:** `SimpleFCFSScheduler` uses a FIFO `collections.deque` to queue and execute movie and music recommendation jobs in First-Come, First-Served order.

### 🧮 Data Structures (DS)
- **Graph:** An adjacency-list graph (`genre_graph`) performs a 1-hop traversal to suggest related genres (e.g., selecting `Action` suggests `Thriller`, `Adventure`, `Sci-Fi`).

---

## 🛠️ Setup & Installation

### 1. Prerequisites
- Python 3.8+
- `git`

### 2. Clone the Repository
```bash
git clone https://github.com/Avik222/PBL.git
cd PBL
```

### 3. Set Up Virtual Environment
```bash
# Create the environment
python -m venv env

# Activate on macOS/Linux
source env/bin/activate

# Activate on Windows (PowerShell)
.\env\Scripts\Activate.ps1
```

### 4. Install Dependencies
```bash
pip install -r requirements.txt
```

### 5. Set Up Your Gemini API Key (Optional for Manual Mode)
Get an API key from **Google AI Studio** and set `GEMINI_API_KEY`:

**macOS/Linux:**
```bash
export GEMINI_API_KEY="YOUR_API_KEY_HERE"
```

**Windows (PowerShell):**
```powershell
$env:GEMINI_API_KEY="YOUR_API_KEY_HERE"
```

*(Optional)* Override the default Gemini model:
```powershell
$env:GEMINI_MODEL="gemini-2.5-flash"
```

### 6. Run the Application
Ensure `dataset.csv` is in the project root, then run:
```bash
python pj.py
```

### 7. Run Tests
```bash
python -m unittest discover -s tests -v
```
