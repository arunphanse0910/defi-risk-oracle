"""
inference.py
-------------
Loads the trained model and scores a single simulated transaction, producing
the risk_probability that the oracle_client will publish on-chain. This is
the only file that "knows" how to run the model -- everything downstream
(oracle, contract) only ever sees the resulting bounded integer score.

Usage as a library:
    from inference import score_transaction
    result = score_transaction({
        "amount": 85000, "wallet_age": 12, "transaction_frequency": 42,
        "failed_transactions": 9, "unique_counterparties": 38,
        "contract_interactions": 21, "amount_deviation": 4.72,
    })

Usage as a CLI (JSON on stdin or --features flag):
    python inference.py --features '{"amount":1200,"wallet_age":450,"transaction_frequency":3,"failed_transactions":0,"unique_counterparties":5,"contract_interactions":2,"amount_deviation":0.15}'
"""

import argparse
import json

import joblib
import pandas as pd

FEATURES = [
    "amount",
    "wallet_age",
    "transaction_frequency",
    "failed_transactions",
    "unique_counterparties",
    "contract_interactions",
    "amount_deviation",
]

_MODEL_CACHE = {}


def load_model(model_path="../models/risk_model_v1.pkl"):
    if model_path not in _MODEL_CACHE:
        _MODEL_CACHE[model_path] = joblib.load(model_path)
    return _MODEL_CACHE[model_path]


def score_transaction(features: dict, model_path="../models/risk_model_v1.pkl") -> dict:
    """Returns risk_probability (float 0-1) and the bounded on-chain integer form (0-10000)."""
    model = load_model(model_path)
    row = pd.DataFrame([{k: features[k] for k in FEATURES}])
    proba = float(model.predict_proba(row)[0][1])
    proba = max(0.0, min(1.0, proba))  # clamp, defensive
    onchain_score = round(proba * 10000)
    return {
        "risk_probability": round(proba, 4),
        "onchain_score": onchain_score,
        "prediction": "HIGH_RISK" if proba >= 0.5 else "LOW_RISK",
    }


def main():
    parser = argparse.ArgumentParser(description="Score a simulated transaction")
    parser.add_argument("--features", type=str, help="JSON feature dict")
    parser.add_argument("--features-file", type=str, help="Path to a JSON feature file")
    parser.add_argument("--model", type=str, default="../models/risk_model_v1.pkl")
    args = parser.parse_args()

    if args.features_file:
        with open(args.features_file, "r", encoding="utf-8") as f:
            features = json.load(f)
    elif args.features:
        features = json.loads(args.features)
    else:
        raise SystemExit("Provide either --features or --features-file")
    result = score_transaction(features, args.model)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
