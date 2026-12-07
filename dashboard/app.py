"""
app.py -- Streamlit dashboard for the DeFi Risk Signal Oracle & Circuit
Breaker project.

Four panels, matching the project brief:
  1. AI Risk Prediction   -- run the off-chain model on a simulated transaction
  2. Blockchain Signal    -- what the oracle would publish (or did publish, if connected)
  3. Policy Decision      -- the deterministic APPROVE/BLOCK/REJECT outcome
  4. Audit Log            -- history of signals/decisions for this session

The dashboard can run in two modes:
  - Offline / simulation mode (default): runs the model locally and simulates
    the on-chain policy logic in Python so it always works, even without a
    running Hardhat node. This is what most demo screenshots will use.
  - Live chain mode: if a local Hardhat node is running and the contract is
    deployed, toggle "Connect to live chain" in the sidebar to read/write
    real transactions through web3.py.

Run:
    streamlit run app.py
"""

import json
import sys
import time
from datetime import datetime, timezone

import pandas as pd
import streamlit as st

sys.path.append("../ai")
from inference import score_transaction  # noqa: E402

st.set_page_config(page_title="DeFi Risk Signal Oracle", layout="wide")

MODEL_PATH = "../models/risk_model_v1.pkl"
META_PATH = "../models/model_metadata.json"
ORACLE_CONFIG_PATH = "../oracle/oracle_config.json"

DEFAULT_THRESHOLD = 0.70  # matches THRESHOLD = 7000 on-chain

# ---------------------------------------------------------------------------
# Session state (in-memory audit log for this browser session)
# ---------------------------------------------------------------------------
if "audit_log" not in st.session_state:
    st.session_state.audit_log = []

if "signals" not in st.session_state:
    # subjectActionId (string key) -> {score, model_digest, published_at, expires_at}
    st.session_state.signals = {}


def load_model_metadata():
    try:
        with open(META_PATH) as f:
            return json.load(f)
    except FileNotFoundError:
        return None


def simulate_policy_decision(subject_action_key, threshold, now_ts, paused):
    """Mirrors the Solidity evaluateAction() logic in Python for offline demoing."""
    sig = st.session_state.signals.get(subject_action_key)
    if paused:
        return "REJECTED", "circuit breaker paused"
    if sig is None:
        return "REJECTED", "no signal published"
    if now_ts > sig["expires_at"]:
        return "REJECTED", "signal expired (stale)"
    if sig["score"] >= threshold * 10000:
        return "BLOCKED", "score >= threshold"
    return "APPROVED", "score < threshold"


# ---------------------------------------------------------------------------
# Sidebar
# ---------------------------------------------------------------------------
st.sidebar.title("⚙️ Configuration")
threshold = st.sidebar.slider("Policy risk threshold", 0.0, 1.0, DEFAULT_THRESHOLD, 0.01)
ttl_seconds = st.sidebar.number_input("Signal TTL (seconds)", min_value=5, max_value=3600, value=600)
oracle_authorized = st.sidebar.checkbox("Simulate authorized oracle account", value=True)
paused = st.sidebar.checkbox("Circuit breaker: PAUSED", value=False)

st.sidebar.markdown("---")
st.sidebar.caption(
    "Sandbox project. No real funds, lending, trading, or on-chain value "
    "transfer occurs anywhere in this dashboard."
)

meta = load_model_metadata()
if meta:
    st.sidebar.markdown("**Loaded model**")
    st.sidebar.code(f"version: {meta['model_version']}\ndigest:  {meta['model_digest_sha256'][:16]}...")

st.title("🛡️ DeFi Risk Signal Oracle & Circuit Breaker")
st.caption(
    "AI risk prediction (off-chain, probabilistic) → Oracle publication → "
    "Deterministic on-chain policy (approve / block / reject)"
)

# ---------------------------------------------------------------------------
# Transaction input
# ---------------------------------------------------------------------------
st.subheader("Simulated Transaction")

preset = st.selectbox(
    "Load a preset transaction",
    ["Custom", "Typical low-risk", "Typical high-risk", "Borderline / adversarial-style"],
)

presets = {
    "Typical low-risk": dict(amount=1200.0, wallet_age=450, transaction_frequency=3,
                              failed_transactions=0, unique_counterparties=5,
                              contract_interactions=2, amount_deviation=0.15),
    "Typical high-risk": dict(amount=85000.0, wallet_age=12, transaction_frequency=42,
                               failed_transactions=9, unique_counterparties=38,
                               contract_interactions=21, amount_deviation=4.72),
    "Borderline / adversarial-style": dict(amount=85000.0, wallet_age=900, transaction_frequency=42,
                                            failed_transactions=0, unique_counterparties=38,
                                            contract_interactions=21, amount_deviation=0.9),
}
p = presets.get(preset, presets["Typical low-risk"])

col1, col2, col3, col4 = st.columns(4)
with col1:
    subject_id = st.text_input("Subject (wallet) ID", value="wallet_demo_01")
    amount = st.number_input("Transaction amount", value=float(p["amount"]))
with col2:
    action_id = st.text_input("Action ID", value="swap")
    wallet_age = st.number_input("Wallet age (days)", value=int(p["wallet_age"]))
with col3:
    transaction_frequency = st.number_input("Recent tx frequency", value=int(p["transaction_frequency"]))
    failed_transactions = st.number_input("Recent failed tx", value=int(p["failed_transactions"]))
with col4:
    unique_counterparties = st.number_input("Unique counterparties", value=int(p["unique_counterparties"]))
    contract_interactions = st.number_input("Contract interactions", value=int(p["contract_interactions"]))

amount_deviation = st.slider("Amount deviation from wallet norm", 0.0, 6.0, float(p["amount_deviation"]))

run_clicked = st.button("▶ Run risk assessment & publish signal", type="primary")

# ---------------------------------------------------------------------------
# Pipeline
# ---------------------------------------------------------------------------
if run_clicked:
    features = dict(
        amount=amount, wallet_age=wallet_age, transaction_frequency=transaction_frequency,
        failed_transactions=failed_transactions, unique_counterparties=unique_counterparties,
        contract_interactions=contract_interactions, amount_deviation=amount_deviation,
    )

    result = score_transaction(features, model_path=MODEL_PATH)
    now_ts = int(time.time())
    subject_action_key = f"{subject_id}:{action_id}"

    if oracle_authorized:
        st.session_state.signals[subject_action_key] = {
            "score": result["onchain_score"],
            "model_digest": (meta or {}).get("model_digest_sha256", "unknown")[:16] + "...",
            "published_at": now_ts,
            "expires_at": now_ts + ttl_seconds,
        }
        publish_status = "Published by authorized oracle ✅"
    else:
        publish_status = "Publish REJECTED: unauthorized oracle account ❌"

    decision, reason = simulate_policy_decision(subject_action_key, threshold, now_ts, paused)

    st.session_state.audit_log.append({
        "timestamp": datetime.fromtimestamp(now_ts, tz=timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC"),
        "subject_action": subject_action_key,
        "score": result["onchain_score"] if oracle_authorized else "-",
        "model_version": (meta or {}).get("model_version", "-"),
        "decision": decision if oracle_authorized else "REJECTED",
        "reason": reason if oracle_authorized else "unauthorized oracle",
    })

    panel1, panel2, panel3 = st.columns(3)

    with panel1:
        st.markdown("### 🤖 AI Risk Prediction")
        st.metric("Risk Score", f"{result['risk_probability']*100:.1f}%")
        st.progress(result["risk_probability"])
        st.write(f"**Model:** {(meta or {}).get('model_version', 'n/a')}")
        st.write(f"**Digest:** `{(meta or {}).get('model_digest_sha256', 'n/a')[:16]}...`")
        st.write(f"**Prediction:** {result['prediction']}")

    with panel2:
        st.markdown("### ⛓️ Blockchain Signal")
        st.write(f"**Oracle authorized:** {'✅ Yes' if oracle_authorized else '❌ No'}")
        if oracle_authorized:
            sig = st.session_state.signals[subject_action_key]
            st.write(f"**Published:** {datetime.fromtimestamp(sig['published_at'], tz=timezone.utc).strftime('%H:%M:%S UTC')}")
            st.write(f"**Expires:** {datetime.fromtimestamp(sig['expires_at'], tz=timezone.utc).strftime('%H:%M:%S UTC')}")
            st.write("**Signal status:** VALID")
        else:
            st.write("No signal recorded (publish was rejected).")

    with panel3:
        st.markdown("### ⚖️ Policy Decision")
        st.write(f"**Threshold:** {threshold*100:.0f}%")
        st.write(f"**Score:** {result['onchain_score']/100:.1f}%" if oracle_authorized else "**Score:** n/a")
        color = {"APPROVED": "green", "BLOCKED": "red", "REJECTED": "orange"}
        final_decision = decision if oracle_authorized else "REJECTED"
        st.markdown(f"## :{color[final_decision]}[{final_decision}]")
        st.caption(f"Reason: {reason if oracle_authorized else 'unauthorized oracle'}")

st.markdown("---")

# ---------------------------------------------------------------------------
# Audit log
# ---------------------------------------------------------------------------
st.subheader("📜 Audit Log")
if st.session_state.audit_log:
    df = pd.DataFrame(st.session_state.audit_log)
    st.dataframe(df, use_container_width=True)
    if st.button("Clear audit log"):
        st.session_state.audit_log = []
        st.session_state.signals = {}
        st.rerun()
else:
    st.info("No signals published yet in this session. Run an assessment above.")

st.markdown("---")
st.caption(
    "This dashboard runs the deterministic policy logic in Python for offline demoing. "
    "The authoritative version of this logic lives in "
    "`blockchain/contracts/RiskOracleCircuitBreaker.sol` and is what actually executes on-chain."
)
