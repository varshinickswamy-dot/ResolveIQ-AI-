import re
from collections import Counter

ERROR_PATTERNS = {
    "database": ("database", "sql", "connection refused", "deadlock", "timeout"),
    "network": ("connection reset", "dns", "network unreachable", "socket"),
    "application": ("exception", "traceback", "http 500", "http 503", "panic"),
    "authentication": ("unauthorized", "forbidden", "invalid token", "401", "403"),
}

def analyze_logs(lines: list[str]) -> dict:
    findings, counts = [], Counter()
    for index, raw in enumerate(lines):
        line = raw[:4000]
        lower = line.lower()
        categories = [name for name, terms in ERROR_PATTERNS.items() if any(term in lower for term in terms)]
        severity = "error" if re.search(r"\b(error|exception|fatal|critical|failed)\b", lower) else "info"
        if severity == "error":
            counts["error"] += 1
        if re.search(r"\b(warn|warning)\b", lower):
            counts["warning"] += 1
        if categories or severity == "error":
            findings.append({"line_number": index + 1, "severity": severity,
                             "categories": categories or ["unclassified"], "message": line[:500]})
    return {"total_lines": len(lines), "error_count": counts["error"],
            "warning_count": counts["warning"], "findings": findings[:100],
            "note": "Rule-based baseline only; findings are indicators, not confirmed root causes."}

def retrieve_knowledge(query: str, articles: list) -> list:
    terms = set(re.findall(r"[a-z0-9]{3,}", query.lower()))
    ranked = []
    for article in articles:
        text = f"{article.title} {article.body} {article.tags}".lower()
        score = sum(term in text for term in terms)
        if score:
            ranked.append((score, article))
    ranked.sort(key=lambda item: item[0], reverse=True)
    return [{"id": a.id, "title": a.title, "body": a.body[:1200], "match_score": score}
            for score, a in ranked[:5]]
