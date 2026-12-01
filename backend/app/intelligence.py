from pathlib import Path
import joblib
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

MODEL_PATH = Path(__file__).resolve().parents[1] / "artifacts" / "incident_classifier.joblib"

CATEGORY_RULES = {
    "database": ("database", "sql", "query", "deadlock", "connection pool", "postgres", "mysql"),
    "network": ("dns", "network", "socket", "latency", "packet", "connection reset", "gateway"),
    "authentication": ("login", "token", "authentication", "unauthorized", "forbidden", "permission"),
    "application": ("exception", "crash", "http 500", "http 503", "api", "service", "bug"),
}

def classify_incident(text: str) -> dict:
    cleaned = text.strip()
    if MODEL_PATH.exists():
        model = joblib.load(MODEL_PATH)
        prediction = str(model.predict([cleaned])[0])
        probabilities = getattr(model, "predict_proba", None)
        result = {"category": prediction, "method": "trained_tfidf_model"}
        if probabilities:
            result["model_probability"] = round(float(max(probabilities([cleaned])[0])), 4)
        return result
    lower = cleaned.lower()
    scores = {category: sum(term in lower for term in terms) for category, terms in CATEGORY_RULES.items()}
    best = max(scores, key=scores.get)
    if scores[best] == 0:
        best = "other"
    return {"category": best, "method": "transparent_keyword_fallback",
            "note": "Train the TF-IDF classifier to enable model-based predictions."}

def find_related_incidents(query: str, incidents: list, limit: int = 5) -> list:
    candidates = [item for item in incidents if (item.title + " " + item.description).strip()]
    if not candidates:
        return []
    documents = [query] + [item.title + " " + item.description for item in candidates]
    matrix = TfidfVectorizer(stop_words="english", ngram_range=(1, 2)).fit_transform(documents)
    scores = cosine_similarity(matrix[0:1], matrix[1:]).flatten()
    ranked = sorted(zip(scores, candidates), key=lambda pair: pair[0], reverse=True)
    return [
        {"id": item.id, "title": item.title, "category": item.category,
         "priority": item.priority, "status": item.status, "similarity": round(float(score), 4)}
        for score, item in ranked[:limit] if score >= 0.05
    ]
