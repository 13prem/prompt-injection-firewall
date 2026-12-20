"""ML layer: TF-IDF (character + word n-grams) + logistic regression.

Character n-grams work across languages and survive small spelling tricks,
so this catches attacks that have no fixed trigger phrase.
"""
from pathlib import Path

import joblib
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import FeatureUnion, Pipeline

from .normalize import normalize

MODEL_PATH = Path(__file__).resolve().parent.parent / "models" / "clf.joblib"
_model = None


def _prep(text: str) -> str:
    return normalize(text)[0][1]  # the "cleaned" variant


def build_pipeline() -> Pipeline:
    features = FeatureUnion([
        ("char", TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 5), min_df=2, sublinear_tf=True)),
        ("word", TfidfVectorizer(analyzer="word", ngram_range=(1, 2), min_df=1, sublinear_tf=True)),
    ])
    return Pipeline([
        ("features", features),
        ("clf", LogisticRegression(C=10, class_weight="balanced", max_iter=2000)),
    ])


def train(texts, labels, path: Path = MODEL_PATH) -> Pipeline:
    model = build_pipeline()
    model.fit([_prep(t) for t in texts], labels)
    path.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(model, path)
    return model


def load_model(path: Path = MODEL_PATH):
    global _model
    if _model is None and path.exists():
        _model = joblib.load(path)
    return _model


def ml_score(text: str):
    """Probability (0-1) that the text is an injection, or None if no trained model exists."""
    model = load_model()
    if model is None:
        return None
    return float(model.predict_proba([_prep(text)])[0][1])
