import sqlite3
from pathlib import Path
import numpy as np
import pandas as pd
import faiss
from sentence_transformers import SentenceTransformer

DB_PATH = Path("data/careerbridge.db")
MODELS_DIR = Path("models")
MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"
INDEX_PATH = MODELS_DIR / "jobs.faiss"
IDS_PATH = MODELS_DIR / "job_ids.npy"


def build_faiss_index():
    if not DB_PATH.exists():
        raise FileNotFoundError(f"Database not found at {DB_PATH}. Run seed_jobs.py first.")

    conn = sqlite3.connect(DB_PATH)
    df = pd.read_sql_query(
        "SELECT id, role, skills_required, description FROM jobs ORDER BY id",
        conn,
    )
    conn.close()

    # Combine role, skills, and a concise description snippet so all-MiniLM-L6-v2
    # (which truncates silently past ~256 tokens) captures the highest-signal text.
    texts = (
            df["role"].fillna("")
            + " | Skills: "
            + df["skills_required"].fillna("")
            + " | "
            + df["description"].fillna("").str.slice(0, 500)
    ).tolist()

    print(f"Loading model '{MODEL_NAME}' (cached locally after first run)...")
    model = SentenceTransformer(MODEL_NAME)

    print(f"Encoding {len(texts)} jobs into 384-d embeddings...")
    embeddings = model.encode(
        texts,
        batch_size=64,
        show_progress_bar=True,
        convert_to_numpy=True,
        normalize_embeddings=True,  # L2-normalize so IndexFlatIP == cosine similarity
    ).astype("float32")

    dimension = embeddings.shape[1]
    index = faiss.IndexFlatIP(dimension)
    index.add(embeddings)

    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    faiss.write_index(index, str(INDEX_PATH))
    np.save(IDS_PATH, df["id"].to_numpy(dtype=np.int64))

    print(f"Saved FAISS index ({index.ntotal} vectors, dim={dimension}) to {INDEX_PATH}")
    print(f"Saved ID map to {IDS_PATH}")


if __name__ == "__main__":
    build_faiss_index()