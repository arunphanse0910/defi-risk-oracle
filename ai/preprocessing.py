"""
preprocessing.py
-----------------
Loads the synthetic transaction CSV, splits into train/test sets, and
persists the split (as parquet-free CSVs, to keep dependencies light) so
train_model.py and evaluate_model.py operate on identical data.

Run:
    python preprocessing.py --in ../data/synthetic_transactions.csv
"""

import argparse
import pandas as pd
from sklearn.model_selection import train_test_split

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


def load_and_split(path, test_size=0.2, seed=42):
    df = pd.read_csv(path)
    X = df[FEATURES]
    y = df[TARGET]
    ids = df["transaction_id"]

    X_train, X_test, y_train, y_test, id_train, id_test = train_test_split(
        X, y, ids, test_size=test_size, random_state=seed, stratify=y
    )
    return X_train, X_test, y_train, y_test, id_train, id_test


def main():
    parser = argparse.ArgumentParser(description="Preprocess synthetic transaction data")
    parser.add_argument("--in", dest="input", type=str, default="../data/synthetic_transactions.csv")
    parser.add_argument("--test_size", type=float, default=0.2)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--out_dir", type=str, default="../data")
    args = parser.parse_args()

    X_train, X_test, y_train, y_test, id_train, id_test = load_and_split(
        args.input, args.test_size, args.seed
    )

    train_df = X_train.copy()
    train_df["transaction_id"] = id_train
    train_df["label"] = y_train
    train_df.to_csv(f"{args.out_dir}/train_transactions.csv", index=False)

    test_df = X_test.copy()
    test_df["transaction_id"] = id_test
    test_df["label"] = y_test
    test_df.to_csv(f"{args.out_dir}/test_transactions.csv", index=False)

    print(f"Train set: {len(train_df)} rows -> {args.out_dir}/train_transactions.csv")
    print(f"Test set:  {len(test_df)} rows -> {args.out_dir}/test_transactions.csv")


if __name__ == "__main__":
    main()
