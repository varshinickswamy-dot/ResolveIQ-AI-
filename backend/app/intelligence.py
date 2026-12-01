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

def build_root_cause_hypotheses(incident, log_lines: list[str], related: list[dict]) -> dict:
    from .services import analyze_logs

    analysis = analyze_logs(log_lines)
    evidence = {}
    for finding in analysis["findings"]:
        for category in finding["categories"]:
            if category == "unclassified":
                continue
            evidence.setdefault(category, {"log_lines": [], "related_incidents": []})
            evidence[category]["log_lines"].append(finding)

    for item in related:
        category = item.get("category", "other")
        if category and category != "other":
            evidence.setdefault(category, {"log_lines": [], "related_incidents": []})
            evidence[category]["related_incidents"].append(item)

    if incident.category and incident.category != "other":
        evidence.setdefault(incident.category, {"log_lines": [], "related_incidents": []})

    hypotheses = []
    for category, sources in evidence.items():
        log_count = len(sources["log_lines"])
        related_count = len(sources["related_incidents"])
        context_match = int(category == incident.category)
        score = (2 * log_count) + related_count + context_match
        hypotheses.append({
            "candidate_category": category,
            "evidence_score": score,
            "supporting_log_lines": [item["line_number"] for item in sources["log_lines"][:5]],
            "related_incident_ids": [item["id"] for item in sources["related_incidents"][:5]],
            "reason": f"{log_count} matching log indicators, {related_count} related incidents, {context_match} incident-context match"
        })
    hypotheses.sort(key=lambda item: item["evidence_score"], reverse=True)
    return {
        "incident_id": incident.id,
        "hypotheses": hypotheses[:5],
        "log_analysis": analysis,
        "method": "evidence aggregation over rule-based log indicators and TF-IDF related incidents",
        "disclaimer": "These are investigation hypotheses, not verified root causes. Evidence score is not a probability; an engineer must validate the underlying events."
    }
