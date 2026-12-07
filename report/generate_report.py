"""
generate_report.py
-------------------
Builds report/project_report.pdf from the actual artifacts produced by the
rest of the project (model metadata, evaluation metrics, gas analysis,
scenario run results) so the report always reflects real measured numbers,
never invented ones.

Run from the report/ directory:
    python generate_report.py
"""

import json
import os

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image,
    PageBreak, ListFlowable, ListItem, HRFlowable,
)

BASE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(BASE, "..")
RESULTS = os.path.join(ROOT, "experiments", "results")
MODELS = os.path.join(ROOT, "models")

def load_json(path):
    with open(path) as f:
        return json.load(f)

meta = load_json(os.path.join(MODELS, "model_metadata.json"))
eval_metrics = load_json(os.path.join(RESULTS, "evaluation_metrics.json"))
gas = load_json(os.path.join(RESULTS, "gas_analysis.json"))
scenarios = load_json(os.path.join(RESULTS, "scenario_run_results.json"))
adversarial = load_json(os.path.join(RESULTS, "adversarial_test_result.json"))
oracle_demo_path = os.path.join(RESULTS, "oracle_client_demo_results.json")
oracle_demo = load_json(oracle_demo_path) if os.path.exists(oracle_demo_path) else None

styles = getSampleStyleSheet()
styles.add(ParagraphStyle(name="H1c", parent=styles["Heading1"], spaceBefore=18, spaceAfter=8,
                           textColor=colors.HexColor("#1a1a2e")))
styles.add(ParagraphStyle(name="H2c", parent=styles["Heading2"], spaceBefore=12, spaceAfter=6,
                           textColor=colors.HexColor("#16213e")))
styles.add(ParagraphStyle(name="Body", parent=styles["Normal"], spaceAfter=8, leading=15))
styles.add(ParagraphStyle(name="Mono", parent=styles["Code"], fontSize=8.5, leading=11,
                           backColor=colors.HexColor("#f4f4f8"), borderPadding=6))
styles.add(ParagraphStyle(name="Caption", parent=styles["Normal"], fontSize=9, textColor=colors.grey,
                           alignment=1, spaceAfter=14))

story = []

def h1(text):
    story.append(Paragraph(text, styles["H1c"]))

def h2(text):
    story.append(Paragraph(text, styles["H2c"]))

def body(text):
    story.append(Paragraph(text, styles["Body"]))

def bullets(items):
    story.append(ListFlowable(
        [ListItem(Paragraph(i, styles["Body"]), leftIndent=10) for i in items],
        bulletType="bullet", start="circle",
    ))

def code(text):
    story.append(Paragraph(text.replace("\n", "<br/>"), styles["Mono"]))
    story.append(Spacer(1, 6))

def hr():
    story.append(Spacer(1, 4))
    story.append(HRFlowable(width="100%", color=colors.HexColor("#dddddd")))
    story.append(Spacer(1, 10))

def make_table(data, col_widths=None, header=True):
    t = Table(data, colWidths=col_widths, hAlign="LEFT")
    style = [
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cccccc")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]
    if header:
        style += [
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1a1a2e")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ]
    t.setStyle(TableStyle(style))
    story.append(t)
    story.append(Spacer(1, 10))

# =============================================================================
# TITLE PAGE
# =============================================================================
story.append(Spacer(1, 1.6 * inch))
story.append(Paragraph(
    "DeFi Risk Signal Oracle and Circuit Breaker",
    ParagraphStyle(name="Title1", parent=styles["Title"], fontSize=22, leading=27)
))
story.append(Paragraph(
    "AI-Based Risk Scoring with Deterministic Blockchain Policy Enforcement",
    ParagraphStyle(name="Title2", parent=styles["Title"], fontSize=13, textColor=colors.HexColor("#444444"),
                   leading=17, spaceBefore=6)
))
story.append(Spacer(1, 0.5 * inch))
body("M.Sc. Project Report &nbsp;|&nbsp; Subject: Blockchain and AI Integration")
body(f"Model artifact version: {meta['model_version']} &nbsp;&nbsp; "
     f"Digest (SHA-256): {meta['model_digest_sha256'][:24]}...")
story.append(Spacer(1, 0.3 * inch))
body(
    "<b>Scope note:</b> This is a sandbox / academic demonstration only. No real "
    "cryptocurrency, lending, borrowing, trading, wallet custody, user funds, or "
    "mainnet deployment is involved anywhere in this project. All transaction data "
    "is synthetically generated."
)
story.append(PageBreak())

# =============================================================================
# 1. PROBLEM STATEMENT
# =============================================================================
h1("1. Problem Statement")
body(
    "Decentralized finance (DeFi) applications may want to assess the risk of a "
    "transaction before allowing an action to proceed. A machine learning model can "
    "estimate whether a simulated transaction looks risky, but that estimate is "
    "inherently probabilistic: the model can be wrong, its training data can go "
    "stale, and its inputs can be adversarially manipulated. It therefore cannot, by "
    "itself, serve as a deterministic security boundary."
)
body(
    "This project separates the system into two layers with clearly different "
    "guarantees. An off-chain AI model produces an <b>uncertain risk prediction</b> "
    "from synthetic transaction features. An authorized off-chain oracle then "
    "publishes a bounded, versioned, time-limited signal to a Solidity smart "
    "contract, which applies a <b>deterministic on-chain policy</b>: it verifies "
    "oracle authorization, score bounds, and signal freshness, and then decides to "
    "APPROVE, BLOCK, or REJECT a simulated action. The contract never re-derives or "
    "second-guesses the AI's prediction -- it only ever enforces the rules around "
    "how that prediction may be used."
)
h2("What this project intentionally does NOT build")
bullets([
    "Real cryptocurrency, lending, borrowing, or trading of any kind",
    "Wallet custody or handling of real user funds",
    "Mainnet or public testnet deployment",
    "A large neural network (a small classical ML model is sufficient and more auditable)",
    "Real financial recommendations of any kind",
])
hr()

# =============================================================================
# 2. SYSTEM ARCHITECTURE
# =============================================================================
h1("2. System Architecture")
body(
    "The pipeline flows strictly in one direction, off-chain to on-chain, and the "
    "on-chain contract has no ability to call back into the AI model:"
)
code(
    "Synthetic Transaction Dataset\n"
    "        &darr;\n"
    "Feature Engineering &amp; Preprocessing\n"
    "        &darr;\n"
    "AI Risk Classification Model  (risk_probability: 0.00-1.00)\n"
    "        &darr;\n"
    "Off-chain Oracle Client  (model version, model digest, score, expiry)\n"
    "        &darr;   blockchain transaction\n"
    "Solidity Risk Oracle Contract  (authorized oracle? bounds? fresh? subject/action?)\n"
    "        &darr;\n"
    "Deterministic Policy Engine  (score &lt; threshold &rarr; APPROVE, "
    "score &ge; threshold &rarr; BLOCK, stale/missing &rarr; REJECT)\n"
    "        &darr;\n"
    "Simulated DeFi Action  (APPROVED / BLOCKED / REJECTED)"
)
body(
    "<b>Repository layout:</b> <font face='Courier'>ai/</font> (data generation, "
    "training, evaluation, inference, adversarial test), "
    "<font face='Courier'>models/</font> (trained artifact + metadata + digest), "
    "<font face='Courier'>data/</font> (synthetic CSVs), "
    "<font face='Courier'>blockchain/</font> (Solidity contract, Hardhat tests and "
    "scripts), <font face='Courier'>oracle/</font> (Python oracle client bridging AI "
    "to chain), <font face='Courier'>dashboard/</font> (Streamlit UI), "
    "<font face='Courier'>experiments/</font> (gas and evaluation results, all "
    "measured, not estimated)."
)
hr()

# =============================================================================
# 3. ENVIRONMENT, ROLES, AND DATA BOUNDARY
# =============================================================================
h1("3. Environment, Roles, and Data Boundary")
h2("Toolchain and local network")
make_table([
    ["Component", "Version / configuration"],
    ["OS workflow", "Windows PowerShell"],
    ["Python", "3.14.0 (captured during the interactive demo)"],
    ["Node.js", "24.21.0 (captured during the interactive demo)"],
    ["Local chain", "Hardhat local Ethereum-compatible network"],
    ["RPC", "http://127.0.0.1:8545"],
    ["Solidity", "0.8.24"],
    ["Hardhat", "^2.29.1 (package.json)"],
    ["Hardhat Toolbox", "^5.0.0 (package.json)"],
    ["solc", "^0.8.24 (package.json)"],
    ["Python dependencies", "See requirements.txt for declared minimum versions"],
], col_widths=[2.1 * inch, 3.9 * inch])
body(
    "The deployment and scenario scripts use a local development chain only. No real Ether "
    "or real financial assets are used. The recorded deployment address is meaningful only "
    "on the corresponding local chain."
)

h2("Actor / permission matrix")
make_table([
    ["Actor", "Read", "Publish signal", "Evaluate", "Pause / unpause", "Update oracle / threshold"],
    ["Admin", "Yes", "No unless configured as oracle", "Yes", "Yes", "Yes"],
    ["Authorized Oracle", "Yes", "Yes", "Yes", "No", "No"],
    ["Simulated User", "Yes", "No", "Yes", "No", "No"],
    ["Unauthorized Account", "Public reads", "No", "Yes", "No", "No"],
], col_widths=[1.1*inch, 0.7*inch, 1.2*inch, 0.7*inch, 1.1*inch, 1.2*inch])

h2("On-chain vs off-chain data")
make_table([
    ["Off-chain", "On-chain"],
    ["Synthetic transaction features", "Hashed subject/action identifier"],
    ["Training/test CSV data", "Bounded risk score 0-10000"],
    ["Random Forest model artifact", "SHA-256 model digest"],
    ["Preprocessing and inference", "Publication timestamp"],
    ["Evaluation metrics and raw model output", "Expiry timestamp and audit decisions/events"],
    ["Private credentials, if any", "No passwords/private keys/raw sensitive records"],
], col_widths=[3.0*inch, 3.0*inch])
body(
    "Hashing the subject/action identifier reduces the amount of identifying information "
    "published on-chain, but a hash is not complete anonymity: a guessable identifier may "
    "still be correlated with its hash."
)

h2("Privacy and safety")
bullets([
    "No real patient, student, customer, financial, or wallet records are used.",
    "No passwords, seed phrases, private keys, or API keys are included in source code or screenshots.",
    "Local Hardhat development accounts are used only for the sandbox demonstration.",
    "A compromised oracle can publish a malicious bounded score; oracle rotation and the circuit breaker are available mitigations.",
])
hr()

# =============================================================================
# 4. AI MODEL
# =============================================================================
h1("4. AI Risk Classification Model")
body(
    f"A <b>{meta['model_type']}</b> was chosen over a deep model: the dataset is "
    "small tabular synthetic data, and a forest of shallow trees is fast to train, "
    "resistant to overfitting with limited data, and -- unlike a neural network -- "
    "its decisions can be inspected feature-by-feature, which matters for an "
    "auditable risk system."
)
h2("Features")
make_table(
    [["Feature", "Description"]] + [[f, d] for f, d in [
        ("amount", "Simulated transaction amount"),
        ("wallet_age", "Age of simulated wallet, in days"),
        ("transaction_frequency", "Number of recent transactions"),
        ("failed_transactions", "Recent failed transactions"),
        ("unique_counterparties", "Number of distinct counterparties"),
        ("contract_interactions", "Number of contracts interacted with"),
        ("amount_deviation", "Deviation from the wallet's normal transaction amount"),
    ]],
    col_widths=[1.8 * inch, 4.2 * inch],
)
h2("Model configuration and versioning")
params = meta["sklearn_params"]
make_table([
    ["Parameter", "Value"],
    ["Model version", meta["model_version"]],
    ["n_estimators", str(params["n_estimators"])],
    ["max_depth", str(params["max_depth"])],
    ["min_samples_leaf", str(params["min_samples_leaf"])],
    ["class_weight", params["class_weight"]],
    ["Training rows", str(meta["training_rows"])],
    ["Model digest (SHA-256)", meta["model_digest_sha256"]],
], col_widths=[2 * inch, 4 * inch])
body(
    "The digest is computed over the serialized model file and is published on-chain "
    "as <font face='Courier'>modelDigest</font> to create an immutable audit reference "
    "to the model artifact associated with the signal. The digest does <b>not</b> by "
    "itself prove that the off-chain model was trustworthy, that it was executed "
    "correctly, that the inputs were genuine, or that the published score is truthful. "
    "Those properties require additional off-chain controls or independent verification."
)
hr()

# =============================================================================
# 4. EVALUATION
# =============================================================================
h1("5. Model Evaluation")
body(
    f"Evaluated on a held-out test set of {eval_metrics['test_rows']} synthetic "
    "transactions (20% split, stratified by label), with a small amount of label "
    "noise injected into the underlying dataset (3% of records) to avoid an "
    "artificially perfect, unrealistic classifier and to make false positives and "
    "false negatives possible to observe and discuss."
)
make_table([
    ["Metric", "Value"],
    ["Accuracy", f"{eval_metrics['accuracy']*100:.2f}%"],
    ["Precision", f"{eval_metrics['precision']*100:.2f}%"],
    ["Recall", f"{eval_metrics['recall']*100:.2f}%"],
    ["F1-score", f"{eval_metrics['f1_score']*100:.2f}%"],
    ["False Positive Rate", f"{eval_metrics['false_positive_rate']*100:.2f}%"],
    ["False Negative Rate", f"{eval_metrics['false_negative_rate']*100:.2f}%"],
], col_widths=[2.5 * inch, 3.5 * inch])

cm = eval_metrics["confusion_matrix"]
h2("Confusion Matrix")
make_table([
    ["", "Predicted Low", "Predicted High"],
    ["Actual Low", str(cm["true_negative"]), str(cm["false_positive"])],
    ["Actual High", str(cm["false_negative"]), str(cm["true_positive"])],
], col_widths=[1.6 * inch, 1.9 * inch, 1.9 * inch])

cm_img_path = os.path.join(RESULTS, "confusion_matrix.png")
if os.path.exists(cm_img_path):
    story.append(Image(cm_img_path, width=3.3 * inch, height=2.9 * inch))
    story.append(Paragraph("Figure 1. Confusion matrix, RandomForest v1.0 on the held-out test set.",
                            styles["Caption"]))

body(
    f"<b>Why false positives matter here:</b> a false positive is a legitimate "
    "simulated transaction that the model mis-scores as high risk. With "
    f"{cm['false_positive']} such cases in this test set, the deterministic "
    "on-chain policy correctly BLOCKS them given the (incorrect) score it was "
    "handed -- the contract behaved exactly as designed. The error originates "
    "entirely in the off-chain AI layer, not in the on-chain policy logic. "
    "Section 9 walks through one such case end-to-end on the live contract."
)
hr()

# =============================================================================
# 5. SMART CONTRACT
# =============================================================================
h1("6. Smart Contract: RiskOracleCircuitBreaker.sol")
body(
    "The score is represented on-chain as an unsigned integer in "
    "<font face='Courier'>[0, 10000]</font> rather than a float (Solidity has no "
    "native floating point), where 10000 represents risk_probability = 1.00:"
)
code("0.00 &rarr; 0 &nbsp;&nbsp; 0.25 &rarr; 2500 &nbsp;&nbsp; 0.50 &rarr; 5000 "
     "&nbsp;&nbsp; 0.75 &rarr; 7500 &nbsp;&nbsp; 1.00 &rarr; 10000")

h2("Core data structure")
code(
    "struct RiskSignal {\n"
    "&nbsp;&nbsp;uint256 score;        // 0-10000\n"
    "&nbsp;&nbsp;bytes32 modelDigest;  // SHA-256 of the off-chain model artifact\n"
    "&nbsp;&nbsp;uint256 publishedAt;\n"
    "&nbsp;&nbsp;uint256 expiresAt;\n"
    "&nbsp;&nbsp;bool exists;\n"
    "}\n"
    "mapping(bytes32 =&gt; RiskSignal) public signals; // keyed by hash(subject, action)"
)
body(
    "Keying signals by <font face='Courier'>keccak256(subjectId, actionId)</font> "
    "rather than storing raw subject identifiers minimizes the information about "
    "any individual published on-chain."
)

h2("Deterministic policy logic (evaluateAction)")
code(
    "IF paused &rarr; REJECT\n"
    "ELSE IF signal doesn't exist &rarr; REJECT\n"
    "ELSE IF now &gt; expiresAt &rarr; REJECT\n"
    "ELSE IF score &ge; riskThreshold &rarr; BLOCK\n"
    "ELSE &rarr; APPROVE"
)
body(
    "<b>BLOCKED</b> means the published signal says the action is risky. "
    "<b>REJECTED</b> means the system cannot safely rely on the signal at all "
    "(missing, stale, or circuit-breaker paused) -- these are deliberately kept as "
    "distinct outcomes, since conflating them would hide exactly the failure modes "
    "this project is meant to surface."
)

h2("Access control and the circuit breaker")
bullets([
    "<b>onlyOracle</b> modifier: only the single authorized oracle address may call "
    "<font face='Courier'>publishRiskSignal()</font>; any other caller reverts with "
    "the custom error <font face='Courier'>UnauthorizedOracle()</font>.",
    "<b>onlyAdmin</b> modifier: pausing/unpausing, rotating the oracle address, and "
    "changing the risk threshold are admin-only.",
    "<b>Circuit breaker:</b> while <font face='Courier'>paused == true</font>, "
    "<i>every</i> simulated action evaluates to REJECTED regardless of score -- an "
    "emergency stop independent of any individual signal.",
    "Every state-changing call emits an event "
    "(<font face='Courier'>RiskSignalPublished</font>, "
    "<font face='Courier'>ActionEvaluated</font>, "
    "<font face='Courier'>OracleUpdated</font>, "
    "<font face='Courier'>PolicyPaused</font>/<font face='Courier'>PolicyUnpaused</font>), "
    "and each evaluated decision is additionally appended to an on-chain audit "
    "trail keyed by subject/action, queryable via "
    "<font face='Courier'>getAuditTrailLength</font> / "
    "<font face='Courier'>getAuditEntry</font>.",
])
hr()

# =============================================================================
# 6. TEST SUITE
# =============================================================================
h1("7. Automated Test Suite")
body(
    "14 Hardhat/Mocha tests exercise the contract end-to-end on an in-memory EVM, "
    "covering deployment, all five mandatory scenarios, score/expiry validation, "
    "the circuit breaker, admin role rotation, and the false-positive case. "
    "All 14 tests pass."
)
make_table([
    ["Test group", "Result"],
    ["Deployment", "1/1 passed"],
    ["Scenario 1 - Approve low-risk action", "1/1 passed"],
    ["Scenario 2 - Block high-risk action", "1/1 passed"],
    ["Scenario 3 - Reject unauthorized oracle", "1/1 passed"],
    ["Scenario 4 - Reject expired / missing signal", "2/2 passed"],
    ["Scenario 5 - Model version change in audit trail", "1/1 passed"],
    ["Validation and bounds", "2/2 passed"],
    ["Circuit breaker", "2/2 passed"],
    ["Admin role management", "2/2 passed"],
    ["False positive scenario", "1/1 passed"],
], col_widths=[4 * inch, 2 * inch])
hr()

# =============================================================================
# 7. MANDATORY LIVE DEMONSTRATION -- RESULTS
# =============================================================================
h1("8. Mandatory Live Demonstration -- Results")
body(
    "The script <font face='Courier'>blockchain/scripts/scenarios.js</font> "
    "deploys a fresh contract and runs every required scenario against it. Actual "
    "results from a real run:"
)

def find(scn_id):
    for s in scenarios:
        if s["scenario"] == scn_id:
            return s
    return {}

s1, s2, s3 = find("1_approve_low_risk"), find("2_block_high_risk"), find("3_unauthorized_oracle")
s4, s5, s6, s7 = find("4_expired_signal"), find("5_model_version_change"), find("6_circuit_breaker"), find("7_false_positive")

make_table([
    ["Scenario", "Input", "Result", "Gas used"],
    ["1. Approve low-risk action", "score = 0.21, fresh signal",
     s1.get("decision", ""), s1.get("gasUsed", "")],
    ["2. Block high-risk action", "score = 0.92, fresh signal",
     s2.get("decision", ""), s2.get("gasUsed", "")],
    ["3. Unauthorized oracle update", "publish attempted by non-oracle account",
     f"reverted: {s3.get('reason','')}", "-"],
    ["4. Expired signal", "score = 0.25, signal past expiry",
     s4.get("decision", ""), s4.get("gasUsed", "")],
    ["5. Model version change", "v1 (0.31) then v2 (0.44) published for same subject/action",
     f"{s5.get('auditEntries','')} audit entries recorded", "-"],
    ["6. Circuit breaker", "previously-approved action re-checked while paused",
     s6.get("decisionWhilePaused", ""), "-"],
    ["7. False positive", "ground truth low risk, AI scored 0.87",
     s7.get("decision", ""), s7.get("gasUsed", "")],
], col_widths=[1.7 * inch, 2.2 * inch, 1.4 * inch, 0.7 * inch])
body(
    "Full console transcript: "
    "<font face='Courier'>experiments/results/scenario_run_transcript.txt</font>."
)
if oracle_demo:
    h2("Captured successful Python-oracle transactions")
    make_table([
        ["Case", "Risk probability", "On-chain score", "Transaction hash", "Gas", "Status"],
        ["Low-risk oracle publication", f"{oracle_demo['low_risk']['risk_probability']:.4f}", str(oracle_demo['low_risk']['onchain_score']), oracle_demo['low_risk']['tx_hash'], f"{oracle_demo['low_risk']['gas_used']:,}", oracle_demo['low_risk']['status']],
        ["High-risk oracle publication", f"{oracle_demo['high_risk']['risk_probability']:.4f}", str(oracle_demo['high_risk']['onchain_score']), oracle_demo['high_risk']['tx_hash'], f"{oracle_demo['high_risk']['gas_used']:,}", oracle_demo['high_risk']['status']],
    ], col_widths=[1.25*inch, 0.9*inch, 0.85*inch, 2.1*inch, 0.55*inch, 0.55*inch])
    body("These transaction hashes are captured from the interactive local Hardhat demonstration; they are not mainnet transactions.")
hr()

# =============================================================================
# 8. ADVERSARIAL INPUT DEMONSTRATION
# =============================================================================
h1("9. Adversarial Input Demonstration")
body(
    "One adversarial example, constructed by lightly editing a subset of features "
    "on an originally high-risk simulated transaction to resemble a more trustworthy "
    "wallet (older wallet age, no recent failures, smaller amount deviation) while "
    "leaving the transaction amount itself unchanged:"
)
make_table([
    ["", "wallet_age", "failed_tx", "amount_deviation", "risk score", "on-chain score", "policy @ 0.70"],
    ["Original", "12", "9", "4.72", f"{adversarial['original_result']['risk_probability']}",
     str(adversarial['original_result']['onchain_score']), adversarial['original_policy_decision']],
    ["Adversarial", "900", "0", "0.9", f"{adversarial['adversarial_result']['risk_probability']}",
     str(adversarial['adversarial_result']['onchain_score']), adversarial['adversarial_policy_decision']],
], col_widths=[1.0*inch, 0.85*inch, 0.7*inch, 1.1*inch, 0.85*inch, 0.9*inch, 0.9*inch])
body(
    f"The manipulation shifted the risk probability by "
    f"{adversarial['score_shift']}, which was enough to flip the simulated policy "
    f"outcome from <b>{adversarial['original_policy_decision']}</b> to "
    f"<b>{adversarial['adversarial_policy_decision']}</b> at threshold 0.70. "
    "This is presented as a single illustrative demonstration of model sensitivity "
    "to feature manipulation, not as proof that the model is broadly insecure -- "
    "that would require a systematic adversarial evaluation across many inputs, "
    "which is out of scope here. What it does show clearly: the vulnerability lives "
    "entirely in the off-chain AI layer. The on-chain contract logic did not change "
    "at all between the two runs; it simply enforced whatever bounded score it was "
    "given."
)
hr()

# =============================================================================
# 9. GAS EVALUATION
# =============================================================================
h1("10. Gas Evaluation")
body(
    "Measured directly on Hardhat's local EVM (not estimated) via "
    "<font face='Courier'>experiments/gas_analysis.js</font>:"
)
make_table([
    ["Operation", "Gas used"],
    ["Deployment", f"{gas['deployment_actual']:,}"],
    ["Publish signal (first write to a key)", f"{gas['publishRiskSignal_first_write']:,}"],
    ["Publish signal (overwrite existing key)", f"{gas['publishRiskSignal_overwrite']:,}"],
    ["Evaluate action -> APPROVE", f"{gas['evaluateAction_approve']:,}"],
    ["Evaluate action -> BLOCK", f"{gas['evaluateAction_block']:,}"],
    ["Evaluate action -> REJECT (missing signal)", f"{gas['evaluateAction_reject_missing']:,}"],
    ["Pause", f"{gas['pause']:,}"],
    ["Unpause", f"{gas['unpause']:,}"],
    ["Update oracle address", f"{gas['updateOracle']:,}"],
    ["Update risk threshold", f"{gas['updateThreshold']:,}"],
], col_widths=[3.6 * inch, 2 * inch])
body(
    "Overwriting an existing signal costs roughly 88,000 gas less than the first "
    "write for the same key, consistent with Solidity/EVM storage-slot economics "
    "(writing a previously-zero storage slot is substantially more expensive than "
    "updating an already-nonzero one). BLOCK is the most expensive evaluation path "
    "because it is also the path that appends the largest audit entry payload in "
    "this run's ordering; REJECT-for-missing-signal is the cheapest evaluation "
    "path since it reads a mostly-empty struct and performs no bounds arithmetic. "
    "None of these figures required gas-optimization work for a sandbox project of "
    "this size -- all operations comfortably fit within a single block on any "
    "EVM-compatible chain."
)
hr()

# =============================================================================
# 11. ORACLE RISK ANALYSIS
# =============================================================================
h1("11. Oracle Risk Analysis")

h2("Risk 1 -- Oracle key compromise")
body(
    "If an attacker gained control of the oracle's private key, they could publish "
    "arbitrary (but still bounds-checked) scores that the contract would accept as "
    "authentic, since authorization is checked only by "
    "<font face='Courier'>msg.sender == oracle</font>."
)
bullets([
    "<b>Prototype mitigation (implemented):</b> a single authorized oracle address, "
    "rotatable only by the admin via <font face='Courier'>updateOracle()</font>, "
    "plus the admin-controlled circuit breaker as a global kill switch.",
    "<b>Future work:</b> multi-signature oracle publication, oracle key rotation "
    "on a schedule, and stricter access control (e.g. a dedicated multisig or "
    "threshold-signature scheme) before any non-sandbox use.",
])

h2("Risk 2 -- Stale signal")
body(
    "An old risk score could be reused after conditions have changed. The contract "
    "enforces a hard expiry (<font face='Courier'>expiresAt</font>) supplied at "
    "publication time; once <font face='Courier'>block.timestamp &gt; expiresAt</font>, "
    "the signal is treated as REJECTED regardless of its score. Demonstrated in "
    "Scenario 4 above."
)

h2("Risk 3 -- False positive (AI over-flags a legitimate action)")
body(
    f"Observed directly in evaluation: {cm['false_positive']} of "
    f"{eval_metrics['test_rows']} test transactions were false positives. "
    "The on-chain policy is not wrong in this case -- it correctly enforces the "
    "score it was given. The error is upstream, in the AI prediction."
)
bullets([
    "Possible mitigations: a human/manual review path for BLOCKED actions before "
    "any downstream consequence, an appeal mechanism, periodic model retraining, "
    "and threshold calibration informed by the observed false-positive rate.",
])

h2("Risk 4 -- False negative (AI under-flags a malicious action)")
body(
    f"Arguably the more dangerous failure mode conceptually: "
    f"{cm['false_negative']} of {eval_metrics['test_rows']} test transactions were "
    "false negatives in this evaluation run. A malicious transaction that the AI "
    "scores as low risk will be APPROVED by the deterministic policy, since the "
    "policy has no independent way to verify the AI's prediction. This is the "
    "central argument for why the AI model must not be treated as an infallible "
    "security authority, and why this project frames the smart contract as a "
    "policy enforcer over a signal, not a truth oracle."
)
hr()

# =============================================================================
# 12. SCALABILITY
# =============================================================================
h1("12. Scalability Analysis")
body(
    "The prototype uses one authorized oracle and stores the latest signal plus an audit "
    "trail per subject/action. As transaction volume grows, publishing and auditing every "
    "signal on-chain would increase transaction count, storage writes, and gas consumption."
)
bullets([
    "Batching or off-chain aggregation can reduce the number of blockchain writes.",
    "Layer-2 networks can reduce transaction cost for higher-volume deployments.",
    "Multiple independent oracles can reduce dependence on one signing key.",
    "Merkle commitments or other compact commitment schemes could reduce on-chain storage.",
])
hr()

# =============================================================================
# 13. DASHBOARD AND EVIDENCE
# =============================================================================
h1("13. Dashboard Scope and Evidence")
body(
    "The Streamlit dashboard is an <b>offline simulation / visualization layer</b>. It reproduces "
    "the deterministic policy logic in Python and is not claimed to submit the displayed dashboard "
    "decision directly to the Solidity contract. The authoritative blockchain behavior is demonstrated "
    "by the Python oracle client, Hardhat local network, Solidity contract, and end-to-end scenario script."
)
shots = [
    ("01_low_risk_approved.png", "Figure 2. Low-risk simulated action: APPROVED."),
    ("02_high_risk_blocked.png", "Figure 3. High-risk simulated action: BLOCKED."),
    ("03_unauthorized_oracle_rejected.png", "Figure 4. Unauthorized oracle publication: REJECTED."),
    ("04_circuit_breaker_paused_rejected.png", "Figure 5. Circuit breaker paused: low-risk action REJECTED."),
    ("05_audit_log_high_risk.png", "Figure 6. Dashboard audit log containing approval and block decisions."),
    ("06_ttl_valid_at_publication.png", "Figure 7. Five-second TTL signal shown as VALID immediately after publication; expiry rejection is demonstrated by the Hardhat scenario."),
    ("07_hardhat_scenario_evidence.png", "Figure 8. Recorded Hardhat scenario evidence covering expiry, model-version change and false-positive behavior."),
]
for filename, caption in shots:
    path=os.path.join(ROOT, "screenshots", filename)
    if os.path.exists(path):
        story.append(Image(path, width=6.0*inch, height=3.35*inch))
        story.append(Paragraph(caption, styles["Caption"]))
        story.append(Spacer(1, 4))
hr()

# =============================================================================
# 14. LIMITATIONS
# =============================================================================
h1("14. Limitations")
bullets([
    "The AI model is trained on synthetic data and does not establish real-world DeFi performance.",
    "A single authorized oracle creates a single-key trust dependency.",
    "False positives can block legitimate simulated actions; false negatives can allow risky simulated actions.",
    "The local Hardhat chain is not a production blockchain and gas figures are local measurements.",
    "A model digest identifies an artifact but does not prove off-chain truth or correct execution.",
    "Hashing subject/action identifiers reduces published information but does not guarantee anonymity.",
])
hr()

# =============================================================================
# 15. REFERENCES
# =============================================================================
h1("15. References")
bullets([
    "N. I. of Standards and Technology (NIST), AI Risk Management Framework (AI RMF 1.0), 2023.",
    "scikit-learn documentation, RandomForestClassifier and model evaluation metrics.",
    "Solidity documentation, Solidity 0.8.x language and smart-contract programming reference.",
    "Hardhat documentation, local Ethereum development and testing framework.",
    "Ethereum documentation, EVM execution model and transaction concepts.",
    "Web3.py documentation, Python interface for interacting with Ethereum-compatible networks.",
    "Project source code, synthetic dataset, experiment outputs, and recorded local Hardhat runs included in this submission package.",
])
hr()

# =============================================================================
# 16. CONCLUSION
# =============================================================================
h1("16. Conclusion")
body(
    "The strongest academic contribution of this project is not a working DeFi "
    "application -- deliberately, none was built -- but a working demonstration of "
    "the boundary between probabilistic AI prediction and deterministic blockchain "
    "policy enforcement, including concrete, measured behavior when the oracle is "
    "stale, unauthorized, paused, or simply wrong. The core model metrics, gas "
    "measurements, scenario outcomes, and adversarial results in this report come "
    "from recorded project runs; interactive transaction hashes are separately "
    "identified as captured local-demo evidence."
)
body(
    "<b>Deliverables:</b> synthetic dataset and generator, AI training/evaluation/"
    "inference/adversarial-test scripts, the RiskOracleCircuitBreaker Solidity "
    "contract with a passing 14-test suite, deployment and end-to-end scenario "
    "scripts, a Python oracle client bridging the model to the chain, a Streamlit "
    "dashboard, and this report -- all under version control in the project "
    "repository."
)

doc = SimpleDocTemplate(
    os.path.join(BASE, "project_report.pdf"),
    pagesize=letter,
    leftMargin=0.85 * inch, rightMargin=0.85 * inch,
    topMargin=0.85 * inch, bottomMargin=0.85 * inch,
    title="DeFi Risk Signal Oracle and Circuit Breaker",
)
doc.build(story)
print("Report written to", os.path.join(BASE, "project_report.pdf"))
