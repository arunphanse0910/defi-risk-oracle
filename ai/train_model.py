"""
train_model.py
---------------
Trains a small RandomForestClassifier on the synthetic transaction dataset,
saves the model artifact and a metadata/versioning record (including a
SHA-256 digest of the serialized model, which is what the oracle publishes
on-chain as `modelDigest`).

Run:
    python train_model.py --train ../data/train_transactions.csv
"""

import argparse
import hashlib
import json
import time

import joblib
import pandas as pd
from sklearn.ensemble import RandomForestClassifier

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

MODEL_VERSION = "v1.0"


def sha256_of_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        h.update(f.read())
    return h.hexdigest()


def main():
    parser = argparse.ArgumentParser(description="Train the risk classification model")
    parser.add_argument("--train", type=str, default="../data/train_transactions.csv")
    parser.add_argument("--model_out", type=str, default="../models/risk_model_v1.pkl")
    parser.add_argument("--meta_out", type=str, default="../models/model_metadata.json")
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    df = pd.read_csv(args.train)
    X = df[FEATURES]
    y = df[TARGET]

    model = RandomForestClassifier(
        n_estimators=200,
        max_depth=8,
        min_samples_leaf=3,
        class_weight="balanced",
        random_state=args.seed,
    )
    model.fit(X, y)

    joblib.dump(model, args.model_out)
    digest = sha256_of_file(args.model_out)

    metadata = {
        "model_version": MODEL_VERSION,
        "model_type": "RandomForestClassifier",
        "sklearn_params": {
            "n_estimators": model.n_estimators,
            "max_depth": model.max_depth,
            "min_samples_leaf": model.min_samples_leaf,
            "class_weight": "balanced",
            "random_state": args.seed,
        },
        "features": FEATURES,
        "target": TARGET,
        "training_rows": len(df),
        "model_digest_sha256": digest,
        "trained_at_unix": int(time.time()),
    }

    with open(args.meta_out, "w") as f:
        json.dump(metadata, f, indent=2)

    # also drop a bare digest file, handy for the oracle client / bytes32 conversion
    with open("../models/model_hash.txt", "w") as f:
        f.write(digest + "\n")

    print(f"Trained {MODEL_VERSION} on {len(df)} rows")
    print(f"Model saved to {args.model_out}")
    print(f"SHA-256 digest: {digest}")
    print(f"Metadata saved to {args.meta_out}")


if __name__ == "__main__":
    main()
