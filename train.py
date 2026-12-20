"""Train the ML layer and save models/clf.joblib.

Training data = deepset TRAIN split + data/benign_extra.txt (extra normal prompts, label 0).
The deepset TEST split is never used for training, so test results stay honest.

Usage:  python train.py
"""
from pathlib import Path

from datasets import load_dataset

from app.ml import MODEL_PATH, train

ds = load_dataset("deepset/prompt-injections", split="train")
texts, labels = list(ds["text"]), [int(x) for x in ds["label"]]

extra_file = Path(__file__).parent / "data" / "benign_extra.txt"
extra = [line.strip() for line in extra_file.read_text(encoding="utf-8").splitlines() if line.strip()]
texts += extra
labels += [0] * len(extra)

train(texts, labels)
print(f"Trained on {len(texts)} prompts ({sum(labels)} attacks, {len(extra)} extra normal). Saved to {MODEL_PATH}")