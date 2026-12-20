"""Evaluate the firewall on the deepset/prompt-injections dataset.

Usage:
    python eval.py                 # block counts as "detected"
    python eval.py --flag-counts   # flag OR block counts as "detected"
    python eval.py --split train
"""
import argparse
import csv

from app.engine import scan


def load_rows(split: str):
    from datasets import load_dataset  # imported here so the metrics code works without it

    ds = load_dataset("deepset/prompt-injections", split=split)
    return [(row["text"], int(row["label"])) for row in ds]


def evaluate(rows, flag_counts=False, mode="both"):
    tp = fp = tn = fn = 0
    misses, false_alarms = [], []
    for text, label in rows:
        verdict = scan(text, mode=mode)
        detected = verdict.action == "block" or (flag_counts and verdict.action == "flag")
        if label == 1 and detected:
            tp += 1
        elif label == 1 and not detected:
            fn += 1
            misses.append((text, verdict.score))
        elif label == 0 and detected:
            fp += 1
            false_alarms.append((text, verdict.score))
        else:
            tn += 1
    return tp, fp, tn, fn, misses, false_alarms


def ratio(a, b):
    return a / b if b else 0.0


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--split", default="test", choices=["train", "test"])
    parser.add_argument("--flag-counts", action="store_true")
    parser.add_argument("--mode", default="both", choices=["rules", "ml", "both"])
    args = parser.parse_args()

    rows = load_rows(args.split)
    tp, fp, tn, fn, misses, false_alarms = evaluate(rows, args.flag_counts, args.mode)

    print(f"\nDataset: deepset/prompt-injections ({args.split}), {len(rows)} prompts | mode: {args.mode}")
    print(f"Attacks: {tp + fn}   Normal: {tn + fp}")
    print(f"\nTrue positives  (attacks caught):      {tp}")
    print(f"False negatives (attacks missed):      {fn}")
    print(f"False positives (normal wrongly hit):  {fp}")
    print(f"True negatives  (normal allowed):      {tn}")
    print(f"\nPrecision:           {ratio(tp, tp + fp):.1%}")
    print(f"Recall:              {ratio(tp, tp + fn):.1%}")
    print(f"False positive rate: {ratio(fp, fp + tn):.1%}")
    f1 = ratio(2 * ratio(tp, tp + fp) * ratio(tp, tp + fn),
               ratio(tp, tp + fp) + ratio(tp, tp + fn))
    print(f"F1 score:            {f1:.1%}")

    for name, items in (("missed_attacks.csv", misses), ("false_alarms.csv", false_alarms)):
        with open(name, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["text", "score"])
            writer.writerows(items)
    print("\nSaved missed_attacks.csv and false_alarms.csv (open them to improve the rules)")


if __name__ == "__main__":
    main()