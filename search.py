import sqlite3
import numpy as np
from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from sentence_transformers import SentenceTransformer
import os

# ----------------------------
# Load embedding model
# ----------------------------
model = SentenceTransformer("all-MiniLM-L6-v2")

# ----------------------------
# Connect to SQLite database
# ----------------------------
conn = sqlite3.connect("data_one.db", check_same_thread=False)
conn.row_factory = sqlite3.Row
cur = conn.cursor()

# ----------------------------
# Load embeddings from DB
# ----------------------------
cur.execute("SELECT id, embedding FROM faculty_embeddings")
rows = cur.fetchall()

faculty_vectors = {}

for row in rows:
    faculty_id = row["id"]
    vector = np.frombuffer(row["embedding"], dtype=np.float32)
    faculty_vectors[faculty_id] = vector

print(f"Loaded {len(faculty_vectors)} embeddings")

# ----------------------------
# FastAPI app
# ----------------------------
app = FastAPI()

templates = Jinja2Templates(directory="templates")

# ----------------------------
# Homepage
# ----------------------------
@app.get("/", response_class=HTMLResponse)
def home(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})


# ----------------------------
# Semantic search function
# ----------------------------
def search_faculty(query, top_k=5):

    query_text = f"Research Areas: {query}"

    query_vector = model.encode(query_text)

    query_vector = query_vector / np.linalg.norm(query_vector)

    similarities = {}

    for faculty_id, vector in faculty_vectors.items():

        score = np.dot(query_vector, vector)

        similarities[faculty_id] = score

    ranked = sorted(similarities.items(), key=lambda x: x[1], reverse=True)

    results = []

    for faculty_id, score in ranked[:top_k]:

        cur.execute("SELECT * FROM faculty3 WHERE id=?", (faculty_id,))
        r = cur.fetchone()

        faculty = dict(r)
        faculty["similarity_score"] = float(score)

        results.append(faculty)

    return results


# ----------------------------
# Search API
# ----------------------------
@app.get("/search")
def search(query: str):

    results = search_faculty(query)

    return {
        "query": query,
        "results": results
    }


# ----------------------------
# Run server locally
# ----------------------------
if __name__ == "__main__":
    import uvicorn
    port = int(os.environ.get("PORT", 8000))
    uvicorn.run("search:app", host="0.0.0.0", port=port)