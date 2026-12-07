"""
adversarial_test.py
--------------------
Single adversarial-input demonstration (project requirement #4):
constructs a high-risk-looking simulated transaction, then shows how
lightly manipulating a subset of features shifts the model's risk score --
without changing the underlying deterministic on-chain policy logic at all.

This is illustrative of *model* sensitivity, not a proof the model is
"broken" from one example, and the report should frame it that way.

Run:
    python adversarial_test.py
"""

import json

from inference import score_transaction

ORIGINAL = {
    "amount": 85000,
    "wallet_age": 12,
    "transaction_frequency": 42,
    "failed_transactions": 9,
    "unique_counterparties": 38,
    "contract_interactions": 21,
    "amount_deviation": 4.72,
}

# Attacker nudges a subset of features to resemble a "trusted" wallet
# (older wallet_age, fewer failed_transactions, lower amount_deviation)
# while keeping the transaction's actual intent/amount unchanged.
ADVERSARIAL = {
    **ORIGINAL,
    "wallet_age": 900,          # artificially aged
    "failed_transactions": 0,   # scrubbed failure history
    "amount_deviation": 0.9,    # smoothed to look closer to "normal"
}


def policy_decision(risk_probability, threshold=0.70):
    return "BLOCK" if risk_probability >= threshold else "APPROVE"


def main():
    threshold = 0.70
    original_result = score_transaction(ORIGINAL)
    adversarial_result = score_transaction(ADVERSARIAL)

    original_decision = policy_decision(original_result["risk_probability"], threshold)
    adversarial_decision = policy_decision(adversarial_result["risk_probability"], threshold)

    report = {
        "original_features": ORIGINAL,
        "original_result": original_result,
        "original_policy_decision": original_decision,
        "adversarial_features": ADVERSARIAL,
        "adversarial_result": adversarial_result,
        "adversarial_policy_decision": adversarial_decision,
        "score_shift": round(
            adversarial_result["risk_probability"] - original_result["risk_probability"], 4
        ),
        "policy_threshold_used_in_demo": threshold,
        "policy_outcome_flipped": original_decision != adversarial_decision,
        "note": (
            "Feature manipulation shifted the OFF-CHAIN model's probability estimate "
            f"enough to flip the simulated policy outcome from {original_decision} to "
            f"{adversarial_decision} at threshold {threshold}. The ON-CHAIN contract itself "
            "did not change at all: it still deterministically compares whatever bounded "
            "score it is given against the fixed threshold, checks oracle authorization, "
            "and checks freshness. The adversarial risk demonstrated here lives entirely "
            "in the off-chain AI layer, not the on-chain policy layer -- which is exactly "
            "the boundary this project is meant to make visible."
        ),
    }

    with open("../experiments/results/adversarial_test_result.json", "w") as f:
        json.dump(report, f, indent=2)

    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
