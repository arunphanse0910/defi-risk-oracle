"""
data_generation.py
-------------------
Generates a synthetic labeled transaction dataset for the DeFi Risk Signal
Oracle project. No real financial, blockchain, or user data is used anywhere
in this project -- every record below is procedurally generated.

Label convention:
    0 = Low Risk
    1 = High Risk

Run:
    python data_generation.py --n 10000 --out ../data/synthetic_transactions.csv
"""

import argparse
import numpy as np
import pandas as pd


FEATURE_COLUMNS = [
    "transaction_id",
    "amount",
    "wallet_age",
    "transaction_frequency",
    "failed_transactions",
    "unique_counterparties",
    "contract_interactions",
    "amount_deviation",
    "label",
]


def generate_low_risk(n, rng):
    """Typical, well-behaved simulated wallets, with some noisy/borderline cases."""
    amount = rng.lognormal(mean=6.5, sigma=0.9, size=n)  # centered ~$650, fatter tail
    wallet_age = rng.integers(5, 2000, size=n)  # days; some newer wallets too
    transaction_frequency = rng.poisson(5, size=n)
    failed_transactions = rng.poisson(0.6, size=n)
    unique_counterparties = rng.integers(1, 14, size=n)
    contract_interactions = rng.integers(0, 9, size=n)
    amount_deviation = np.abs(rng.normal(0.35, 0.45, size=n))
    label = np.zeros(n, dtype=int)
    return amount, wallet_age, transaction_frequency, failed_transactions, \
        unique_counterparties, contract_interactions, amount_deviation, label


def generate_high_risk(n, rng):
    """Anomalous simulated wallets: new, bursty, high failure/fan-out, with overlap."""
    amount = rng.lognormal(mean=8.8, sigma=1.3, size=n)  # larger, fat tail, overlapping low end
    wallet_age = rng.integers(0, 400, size=n)  # mostly new, some older compromised wallets
    transaction_frequency = rng.poisson(18, size=n)
    failed_transactions = rng.poisson(4, size=n)
    unique_counterparties = rng.integers(6, 55, size=n)
    contract_interactions = rng.integers(3, 35, size=n)
    amount_deviation = np.abs(rng.normal(2.0, 1.6, size=n))
    label = np.ones(n, dtype=int)
    return amount, wallet_age, transaction_frequency, failed_transactions, \
        unique_counterparties, contract_interactions, amount_deviation, label


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic DeFi transaction dataset")
    parser.add_argument("--n", type=int, default=10000, help="total number of records")
    parser.add_argument("--high_risk_ratio", type=float, default=0.18,
                         help="fraction of records labeled high risk")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--out", type=str, default="../data/synthetic_transactions.csv")
    args = parser.parse_args()

    rng = np.random.default_rng(args.seed)

    n_high = int(args.n * args.high_risk_ratio)
    n_low = args.n - n_high

    low_cols = generate_low_risk(n_low, rng)
    high_cols = generate_high_risk(n_high, rng)

    data = {}
    field_names = ["amount", "wallet_age", "transaction_frequency", "failed_transactions",
                   "unique_counterparties", "contract_interactions", "amount_deviation", "label"]
    for i, name in enumerate(field_names):
        data[name] = np.concatenate([low_cols[i], high_cols[i]])

    df = pd.DataFrame(data)

    # round/clean types
    df["amount"] = df["amount"].round(2)
    df["wallet_age"] = df["wallet_age"].astype(int)
    df["transaction_frequency"] = df["transaction_frequency"].astype(int)
    df["failed_transactions"] = df["failed_transactions"].astype(int)
    df["unique_counterparties"] = df["unique_counterparties"].astype(int)
    df["contract_interactions"] = df["contract_interactions"].astype(int)
    df["amount_deviation"] = df["amount_deviation"].round(3)
    df["label"] = df["label"].astype(int)

    # shuffle rows so classes are interleaved, then assign ids
    df = df.sample(frac=1.0, random_state=args.seed).reset_index(drop=True)
    df.insert(0, "transaction_id", [f"TX{idx+1:05d}" for idx in range(len(df))])

    # inject a small amount of label noise to simulate ambiguous ground truth
    # (e.g. a legitimate power-user wallet that looks bursty, or a slow-drip
    # malicious wallet that looks quiet) -- this is what makes false positives
    # and false negatives possible during evaluation, which the project
    # explicitly requires us to report and discuss.
    noise_rate = 0.03
    n_flip = int(len(df) * noise_rate)
    flip_idx = rng.choice(df.index, size=n_flip, replace=False)
    df.loc[flip_idx, "label"] = 1 - df.loc[flip_idx, "label"]

    df = df[FEATURE_COLUMNS]
    df.to_csv(args.out, index=False)

    print(f"Generated {len(df)} synthetic transactions -> {args.out}")
    print(df["label"].value_counts(normalize=False).rename({0: "Low Risk", 1: "High Risk"}))


if __name__ == "__main__":
    main()
