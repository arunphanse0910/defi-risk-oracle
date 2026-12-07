"""
oracle_client.py
-----------------
The off-chain oracle client. It is the ONLY component in this project that
is allowed to write to the blockchain's risk-signal storage. Its job is
narrow and mechanical:

  1. Take a simulated transaction's features (or a subject/action id +
     precomputed score).
  2. Run the AI model off-chain to get risk_probability.
  3. Convert the probability into a bounded on-chain integer score
     (0-10000) and compute the subjectActionId hash.
  4. Call publishRiskSignal() on the deployed contract with the score,
     the model's digest, and an expiry timestamp -- publishing nothing
     else about the subject (minimizing on-chain information).

This file intentionally does NOT decide APPROVE/BLOCK/REJECT -- that
decision belongs entirely to the deterministic on-chain policy in
RiskOracleCircuitBreaker.sol.

Requires: pip install web3
Requires a running local chain (e.g. `npx hardhat node`) and a deployed
contract address in oracle_config.json.

Usage:
    python oracle_client.py --subject wallet_123 --action swap --features_file ../data/low_risk_example.json
"""

import argparse
import json
import sys
import time

sys.path.append("../ai")

from inference import score_transaction  # noqa: E402


ABI_PATH = "../blockchain/artifacts/contracts/RiskOracleCircuitBreaker.sol/RiskOracleCircuitBreaker.json"


def load_config(path="oracle_config.json"):
    with open(path) as f:
        return json.load(f)


def load_abi(path=ABI_PATH):
    with open(path) as f:
        artifact = json.load(f)
    return artifact["abi"]


def subject_action_id(w3, subject_id: str, action_id: str) -> bytes:
    """keccak256(subjectId:actionId) -- mirrors the convention used in the test suite."""
    return w3.keccak(text=f"{subject_id}:{action_id}")


def model_digest_bytes32(w3, digest_hex: str) -> bytes:
    """The trained model's SHA-256 hex digest, packed into bytes32 for Solidity."""
    return bytes.fromhex(digest_hex)


def publish_signal(subject_id: str, action_id: str, features: dict, account_index: int = 1):
    """
    account_index=1 by default: Hardhat's local node account[0] is typically
    used as the contract admin/deployer in deploy.js, and account[1] as the
    authorized oracle -- keep these consistent with deploy.js.
    """
    from web3 import Web3

    config = load_config()
    w3 = Web3(Web3.HTTPProvider(config["rpc_url"]))
    if not w3.is_connected():
        raise ConnectionError(
            f"Could not reach local chain at {config['rpc_url']}. "
            "Start it with `npx hardhat node` inside blockchain/."
        )

    abi = load_abi()
    contract_address = config["contract_address"]
    if contract_address == "REPLACE_AFTER_DEPLOY":
        raise ValueError("Set contract_address in oracle_config.json after running deploy.js")

    contract = w3.eth.contract(address=Web3.to_checksum_address(contract_address), abi=abi)

    oracle_account = w3.eth.accounts[account_index]

    # 1. Off-chain AI inference
    result = score_transaction(features, model_path=config["model_path"])
    with open(config["model_metadata_path"]) as f:
        metadata = json.load(f)
    digest_hex = metadata["model_digest_sha256"]

    # 2. Build on-chain payload
    sa_id = subject_action_id(w3, subject_id, action_id)
    digest_b32 = model_digest_bytes32(w3, digest_hex)
    expiry = int(time.time()) + config["signal_ttl_seconds"]

    # 3. Publish (minimal on-chain footprint: hash id + score + digest + expiry only)
    tx_hash = contract.functions.publishRiskSignal(
        sa_id, result["onchain_score"], digest_b32, expiry
    ).transact({"from": oracle_account})
    receipt = w3.eth.wait_for_transaction_receipt(tx_hash)

    return {
        "subject_action_id": sa_id.hex(),
        "off_chain_result": result,
        "model_digest": digest_hex,
        "expiry": expiry,
        "tx_hash": receipt.transactionHash.hex(),
        "gas_used": receipt.gasUsed,
        "status": "success" if receipt.status == 1 else "reverted",
    }


def main():
    parser = argparse.ArgumentParser(description="Publish a risk signal for a simulated transaction")
    parser.add_argument("--subject", type=str, required=True)
    parser.add_argument("--action", type=str, required=True)
    parser.add_argument("--features_json", type=str, help="JSON feature dict")
    parser.add_argument("--features_file", type=str, help="Path to a JSON feature file")
    parser.add_argument("--account_index", type=int, default=1)
    args = parser.parse_args()

    if args.features_file:
        with open(args.features_file, "r", encoding="utf-8") as f:
            features = json.load(f)
    elif args.features_json:
        features = json.loads(args.features_json)
    else:
        raise SystemExit("Provide either --features_json or --features_file")
    result = publish_signal(args.subject, args.action, features, args.account_index)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
