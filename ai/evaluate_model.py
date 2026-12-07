"""
evaluate_model.py
------------------
Evaluates the trained model on the held-out test set. Reports accuracy,
precision, recall, F1, confusion matrix, and false positive / false
negative rates. Also saves a confusion-matrix heatmap image for the report.

False positives matter most for this project: a false positive is a
legitimate simulated action that the AI mis-scores as high risk, which the
deterministic on-chain policy then BLOCKS even though the policy itself
behaved correctly given the (wrong) input it was given.

Run:
    python evaluate_model.py --test ../data/test_transactions.csv
"""

import argparse
import json

import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
)

FEATURES = [
    "amount",
    "wallet_age",
    "transaction_frequency",
    "failed_transactions",
    "unique_counterparties",
    "contract_interactions",
    "amount_deviation",
]
TARGET = "label"


def main():
    parser = argparse.ArgumentParser(description="Evaluate the risk classification model")
    parser.add_argument("--test", type=str, default="../data/test_transactions.csv")
    parser.add_argument("--model", type=str, default="../models/risk_model_v1.pkl")
    parser.add_argument("--out_json", type=str, default="../experiments/results/evaluation_metrics.json")
    parser.add_argument("--out_png", type=str, default="../experiments/results/confusion_matrix.png")
    args = parser.parse_args()

    df = pd.read_csv(args.test)
    X = df[FEATURES]
    y_true = df[TARGET]

    model = joblib.load(args.model)
    y_pred = model.predict(X)
    y_proba = model.predict_proba(X)[:, 1]

    acc = accuracy_score(y_true, y_pred)
    prec = precision_score(y_true, y_pred, zero_division=0)
    rec = recall_score(y_true, y_pred, zero_division=0)
    f1 = f1_score(y_true, y_pred, zero_division=0)

    cm = confusion_matrix(y_true, y_pred, labels=[0, 1])
    tn, fp, fn, tp = cm.ravel()

    fpr = fp / (fp + tn) if (fp + tn) > 0 else 0.0
    fnr = fn / (fn + tp) if (fn + tp) > 0 else 0.0

    results = {
        "test_rows": len(df),
        "accuracy": round(float(acc), 4),
        "precision": round(float(prec), 4),
        "recall": round(float(rec), 4),
        "f1_score": round(float(f1), 4),
        "confusion_matrix": {
            "true_negative": int(tn),
            "false_positive": int(fp),
            "false_negative": int(fn),
            "true_positive": int(tp),
        },
        "false_positive_rate": round(float(fpr), 4),
        "false_negative_rate": round(float(fnr), 4),
    }

    with open(args.out_json, "w") as f:
        json.dump(results, f, indent=2)

    # heatmap for the report
    plt.figure(figsize=(4.5, 4))
    sns.heatmap(
        cm, annot=True, fmt="d", cmap="Blues",
        xticklabels=["Pred Low", "Pred High"],
        yticklabels=["Actual Low", "Actual High"],
    )
    plt.title("Confusion Matrix - Risk Classifier v1.0")
    plt.ylabel("Actual")
    plt.xlabel("Predicted")
    plt.tight_layout()
    plt.savefig(args.out_png, dpi=150)

    print(json.dumps(results, indent=2))
    print(f"\nSaved metrics -> {args.out_json}")
    print(f"Saved confusion matrix plot -> {args.out_png}")

    # flag some false positive examples for the report / demo
    fp_mask = (y_true == 0) & (y_pred == 1)
    if fp_mask.sum() > 0:
        fp_examples = df[fp_mask].copy()
        fp_examples["predicted_score"] = y_proba[fp_mask.values]
        fp_examples.head(5).to_csv("../experiments/results/false_positive_examples.csv", index=False)
        print(f"\n{fp_mask.sum()} false positive(s) in test set. "
              f"Saved up to 5 examples -> ../experiments/results/false_positive_examples.csv")


if __name__ == "__main__":
    main()
