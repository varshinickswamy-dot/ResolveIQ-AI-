"""Train the baseline incident category classifier from a labelled CSV.

Usage: python -m scripts.train_classifier --data data/incidents_sample.csv
The dataset is a small synthetic starter set; evaluate on a real labelled dataset
before relying on predictions in an operational environment.
"""
import argparse
import csv
from pathlib import Path
import joblib
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import classification_report
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline

ROOT = Path(__file__).resolve().parents[1]

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", default=str(ROOT / "data" / "incidents_sample.csv"))
    args = parser.parse_args()
    texts, labels = [], []
    with open(args.data, newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            text, label = row.get("text", "").strip(), row.get("category", "").strip()
            if text and label:
                texts.append(text); labels.append(label)
    if len(texts) < 12 or len(set(labels)) < 2:
        raise SystemExit("Provide at least 12 labelled rows and at least two categories.")
    counts = {label: labels.count(label) for label in set(labels)}
    if min(counts.values()) < 2:
        raise SystemExit("Each category needs at least two examples for a stratified split.")
    x_train, x_test, y_train, y_test = train_test_split(
        texts, labels, test_size=0.25, random_state=42, stratify=labels
    )
    model = Pipeline([
        ("tfidf", TfidfVectorizer(ngram_range=(1, 2), stop_words="english", sublinear_tf=True)),
        ("classifier", LogisticRegression(max_iter=1000, class_weight="balanced"))
    ])
    model.fit(x_train, y_train)
    predictions = model.predict(x_test)
    print(classification_report(y_test, predictions, zero_division=0))
    output = ROOT / "artifacts" / "incident_classifier.joblib"
    output.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(model, output)
    print(f"Saved model to {output}")
    print(f"Holdout examples: {len(y_test)}. Treat this small synthetic-data score as a pipeline smoke test only.")

if __name__ == "__main__":
    main()
