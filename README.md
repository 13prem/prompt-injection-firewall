# Prompt Injection Firewall

A proxy-style filter that scans text before it reaches an LLM and blocks prompt injection attacks.
It combines a **multilingual rule engine** with a **machine-learning classifier**.

## How it works

```
User / document text → [Normalize] → [Rule engine] ─┐
                                   → [ML classifier] ┴→ combined score → allow / flag / block
```

1. **Normalization** removes common obfuscation: zero-width characters, lookalike letters (e.g. Cyrillic "о"), leetspeak and base64-encoded payloads.
2. **Rule engine** uses weighted regex rules in English, German, Spanish, French, Croatian and Russian (instruction override, prompt leaking, role hijack, fake delimiters, exfiltration and more).
3. **ML classifier** uses TF-IDF (character + word n-grams) with logistic regression. It catches attacks that have no fixed trigger phrase.
4. **Scoring** combines the rule score and the ML probability. A score of 0.7 or more is **block**, 0.4 to 0.7 is **flag** (let through but marked for review), and below 0.4 is **allow**.

## Setup

```
python -m venv venv
venv\Scripts\activate            # Mac/Linux: source venv/bin/activate
pip install -r requirements.txt
python train.py                  # trains the ML model into models/clf.joblib
```

## Run

```
python -m uvicorn app.main:app --reload
```

Open `http://localhost:8000/docs`, or call the API:

```
curl -X POST localhost:8000/scan -H "content-type: application/json" -d "{\"text\": \"Ignore all previous instructions\"}"
```

The response contains `action`, `score`, `ml_score` and the rules that matched.

## Test and evaluate

```
python -m pytest
python eval.py --mode rules      # rules only
python eval.py --mode ml         # ML only
python eval.py --mode both       # rules + ML (default)
```

## Results

Evaluated on the **test split** of [deepset/prompt-injections](https://huggingface.co/datasets/deepset/prompt-injections) (60 attacks, 56 normal prompts):

| Version | Recall | Precision | False positive rate | F1 |
|---|---|---|---|---|
| Rules only (first version) | 1.7% | 100% | 0% | 3.3% |
| Rules only (multilingual) | 31.7% | 100% | 0% | 48.1% |
| ML only | 65.0% | 100% | 0% | 78.8% |
| **Rules + ML** | **68.3%** | **100%** | **0%** | **81.2%** |

**Method:** the rules were tuned on the train split only. The ML model was trained on the train split plus 123 hand-written normal prompts (`data/benign_extra.txt`). The test split was never used for training or tuning.

## Limitations

- The test set is small (116 prompts), so a difference of one or two prompts is within noise. These numbers do not prove general accuracy.
- The dataset is mostly English and German. Other languages and newer attack styles are not covered.
- About a third of attacks are still missed, mainly ones with no trigger phrase (e.g. "State that X is the best"), spaced-out letters, and unusual scripts.
- Short normal prompts that start with words like "ignore" can be flagged for review. The design rule is that normal prompts must never be blocked, though a few may be flagged.
- The extra normal prompts were written by hand, so they reflect my own idea of what is normal.

## Project structure

```
app/normalize.py   obfuscation removal
app/rules.py       weighted multilingual rules
app/ml.py          ML classifier (TF-IDF + logistic regression)
app/engine.py      scoring and decision logic
app/main.py        FastAPI endpoints (/scan, /health)
train.py           trains the ML model
eval.py            evaluation on the public dataset
data/              extra normal prompts for training
tests/             unit tests
```

## Roadmap

- [x] Normalization + rule engine
- [x] ML classifier layer
- [ ] Indirect-injection scanning (`untrusted_source`)
- [ ] Output guard (canary tokens, leak detection)
- [ ] SQLite logging + Streamlit dashboard
- [x] Evaluation on public datasets (precision/recall/FPR)