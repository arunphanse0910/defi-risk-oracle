# DeFi Risk Signal Oracle and Circuit Breaker

**M.Sc. Artificial Intelligence — Blockchain and AI Integration**  
**Project:** DeFi Risk Signal Oracle and Circuit Breaker

## 1. Scope

This is a **sandbox / academic demonstration only**. It does not implement real cryptocurrency, lending, borrowing, trading, custody, or transfer of real value. No real Ether is required. All transaction records used by the AI component are synthetic.

The project deliberately separates two different kinds of guarantees:

- **AI (off-chain):** probabilistic risk prediction. The model can be wrong and is not a security oracle by itself.
- **Blockchain (on-chain):** deterministic enforcement of a published signal. The Solidity contract checks oracle authorization, score bounds, freshness, threshold policy, and circuit-breaker state.

The stored model digest is an **audit identifier** for the model artifact associated with a signal. It does **not**, by itself, prove that the off-chain model was trustworthy, that the model was executed correctly, or that the published score is truthful.

---

## 2. Architecture

```text
Synthetic transaction data
        |
        v
Preprocessing / feature engineering
        |
        v
Random Forest risk model (OFF-CHAIN)
        |
        v
Risk probability 0.00-1.00
        |
        v
Oracle client
(model version + digest + bounded score + expiry)
        |
        | Web3 transaction
        v
RiskOracleCircuitBreaker.sol (ON-CHAIN)
        |
        +-- authorized oracle?
        +-- score within 0..10000?
        +-- signal exists?
        +-- signal fresh?
        +-- circuit breaker paused?
        |
        v
Deterministic policy
        |
        +--> APPROVED
        +--> BLOCKED
        +--> REJECTED
```

---

## 3. Repository layout

```text
defi-risk-oracle/
├── ai/                    AI data generation, training, evaluation, inference, adversarial test
├── models/                Trained model artifact, metadata, SHA-256 digest
├── data/                  Synthetic train/test records and reproducible examples
├── blockchain/            Solidity contract, Hardhat config, tests, deployment/scenario/gas scripts
├── oracle/                Python oracle client bridging AI inference to the local chain
├── dashboard/             Streamlit demonstration UI
├── experiments/results/   Measured metrics, gas, deployment and scenario evidence
├── screenshots/           Captured dashboard and scenario evidence
├── report/                Report generator and PDF report
├── requirements.txt       Python dependencies
└── .gitignore
```

---

## 4. Environment and versions

The project was designed and tested as a local development workflow.

### Verified runtime used during the interactive demonstration

| Component | Version / configuration |
|---|---|
| OS workflow | Windows PowerShell |
| Python | 3.14.0 |
| Node.js | 24.21.0 |
| Local blockchain | Hardhat local Ethereum-compatible chain |
| RPC | `http://127.0.0.1:8545` |
| Solidity compiler | 0.8.24 |
| Hardhat | `^2.29.1` declared in `blockchain/package.json` |
| Hardhat Toolbox | `^5.0.0` declared in `blockchain/package.json` |
| solc npm package | `^0.8.24` declared in `blockchain/package.json` |
| scikit-learn | `>=1.4` |
| pandas | `>=2.0` |
| numpy | `>=1.26` |
| joblib | `>=1.3` |
| Streamlit | `>=1.32` |
| web3.py | `>=6.15` |
| reportlab | `>=4.0` |

The Python and npm requirement files intentionally specify compatible minimum versions rather than embedding a machine-specific virtual environment. Run `pip freeze` / `npm list` locally if an examiner requires the exact installed dependency patch versions.

### Solidity

`blockchain/hardhat.config.js` and `blockchain/contracts/RiskOracleCircuitBreaker.sol` both use Solidity **0.8.24**. The repository also contains `manual_compile.js`, which uses the npm `solc` package so the project can compile even when Hardhat cannot download a compiler binary.

---

## 5. Installation

### Python

From the project root:

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

### Node.js / blockchain

Install Node.js LTS or a compatible Node.js release, open a new terminal, then:

```powershell
cd blockchain
npm install
```

Do **not** install Hardhat, ethers, or solc globally. `npm install` reads `package.json` and installs the project dependencies locally.

---

## 6. AI pipeline

```powershell
cd ai
python data_generation.py --n 10000 --out ../data/synthetic_transactions.csv
python preprocessing.py --in ../data/synthetic_transactions.csv
python train_model.py --train ../data/train_transactions.csv
python evaluate_model.py --test ../data/test_transactions.csv
python adversarial_test.py
```

The model is a `RandomForestClassifier` with the reproducible configuration stored in `models/model_metadata.json`.

### Features

- amount
- wallet_age
- transaction_frequency
- failed_transactions
- unique_counterparties
- contract_interactions
- amount_deviation

### Reproducible inference

PowerShell JSON quoting can be inconvenient, so the project supports a JSON file as well as an inline JSON argument:

```powershell
python inference.py --features-file ../data/low_risk_example.json
python inference.py --features-file ../data/high_risk_example.json
```

The model output contains `risk_probability`, `onchain_score` (0-10000), and `prediction`.

---

## 7. Blockchain compile and tests

```powershell
cd blockchain
npm run compile
npm test
```

The included contract test suite covers deployment, approval, blocking, unauthorized publication, stale/missing signals, model-version audit records, score/expiry validation, circuit breaker behavior, admin role management, and the false-positive case.

Expected result for the included run: **14/14 tests passing**.

---

## 8. Local deployment

### Terminal 1 — start the local chain

```powershell
cd blockchain
npx hardhat node
```

If you see `EADDRINUSE 127.0.0.1:8545`, a Hardhat node is already running. Do not start a second node.

### Terminal 2 — deploy

```powershell
cd blockchain
npm run compile
npm run deploy:local
```

The deployment script records the contract address, admin, oracle and threshold in `experiments/results/deployment_info.json` and updates `oracle/oracle_config.json`.

The included recorded deployment was:

| Item | Recorded value |
|---|---|
| Contract | `RiskOracleCircuitBreaker` |
| Address | `0x5FbDB2315678afecb367f032d93F642f64180aa3` |
| Admin | `0xf39Fd6e51aad88F6F4ce6aB8827279cffFb92266` |
| Oracle | `0x70997970C51812dc3A010C7d01b50e0d17dc79C8` |
| Threshold | `7000` (70%) |
| Network | local Hardhat |

This address is only meaningful on the corresponding local development chain and is not a public/mainnet deployment.

---

## 9. Interactive oracle demonstration

The Python oracle performs the actual off-chain AI inference and sends the signal to the local Solidity contract.

```powershell
cd oracle
python oracle_client.py --subject wallet_demo --action swap --features_file ../data/low_risk_example.json
python oracle_client.py --subject wallet_high_risk --action swap --features_file ../data/high_risk_example.json
```

The oracle publishes only:

- hashed subject/action identifier
- bounded risk score
- model digest
- publication/expiry information

Raw transaction features remain off-chain.

A captured successful local run produced low-risk and high-risk signals with successful transaction hashes and gas measurements; these are documented in the report/evidence folder.

---

## 10. End-to-end mandatory scenarios

Run:

```powershell
cd blockchain
npm run scenarios
```

The recorded run demonstrated:

| Scenario | Result |
|---|---|
| Low-risk score 0.21 | APPROVED |
| High-risk score 0.92 | BLOCKED |
| Unauthorized oracle | REVERTED with `UnauthorizedOracle` |
| Expired 5-second signal | REJECTED |
| Model v1 → v2 | Two audit entries recorded |
| Circuit breaker paused | REJECTED |
| False-positive AI result | BLOCKED |

The machine-readable output is stored in `experiments/results/scenario_run_results.json`; the recorded console transcript is in `experiments/results/scenario_run_transcript.txt`.

---

## 11. Gas observations

The included measured local-run gas results are stored in `experiments/results/gas_analysis.json`.

| Operation | Gas used |
|---|---:|
| Contract deployment | 725,929 |
| `publishRiskSignal` — first write | 138,052 |
| `publishRiskSignal` — overwrite | 49,764 |
| `evaluateAction` — approve | 130,266 |
| `evaluateAction` — block | 150,177 |
| `evaluateAction` — reject missing signal | 108,217 |
| `pause` | 46,662 |
| `unpause` | 24,734 |
| `updateOracle` | 30,510 |
| `updateThreshold` | 30,019 |

These are local Hardhat measurements, not estimates of Ethereum mainnet fees.

---

## 12. Actor / permission matrix

| Actor | Read | Publish risk signal | Evaluate action | Pause/unpause | Update oracle/threshold |
|---|---:|---:|---:|---:|---:|
| Admin | Yes | No, unless also configured as oracle | Yes | Yes | Yes |
| Authorized Oracle | Yes | Yes | Yes | No | No |
| Simulated User | Yes | No | Yes | No | No |
| Unauthorized Account / Attacker | Public chain reads | No | Yes | No | No |

The smart contract enforces the oracle/admin permissions with `onlyOracle` and `onlyAdmin` modifiers.

---

## 13. On-chain vs off-chain data

| Off-chain | On-chain |
|---|---|
| Synthetic transaction features | Hashed subject/action identifier |
| Training/test CSV data | Bounded score 0-10000 |
| Random Forest model artifact | SHA-256 model digest |
| Model preprocessing/inference | Publication timestamp |
| Raw feature values | Expiry timestamp |
| Evaluation metrics | Audit decision/events |
| Sensitive/private credentials, if any, kept outside source | No private keys or passwords |

The design minimizes information published on-chain. A hash is not a guarantee of anonymity; if the original identifier is guessable, it may be correlated with the hash.

---

## 14. Privacy and safety

- No real Ether or real financial assets are used.
- No real patient, student, customer, wallet, or financial records are used.
- No passwords, private keys, seed phrases, or API keys are committed to the repository.
- Local Hardhat development accounts are used only for the sandbox demonstration.
- `node_modules/`, Python caches and other generated local files are ignored by `.gitignore`.
- A compromised authorized oracle can publish a malicious bounded score; oracle rotation and the admin-controlled circuit breaker are available as mitigations.
- A false positive can block a legitimate simulated action; a false negative can allow a risky simulated action. The contract cannot independently determine whether the AI prediction is correct.

---

## 15. Dashboard scope

The Streamlit dashboard is an **offline simulation / visualization layer**. It reproduces the deterministic policy logic in Python for demonstration purposes. It is **not claimed to submit the displayed dashboard decisions directly to the Solidity contract**.

The authoritative on-chain behavior is demonstrated separately through:

```text
oracle/oracle_client.py
        +
Hardhat local node
        +
RiskOracleCircuitBreaker.sol
        +
blockchain/scripts/scenarios.js
```

This distinction is deliberate so the project does not overclaim what the dashboard implements.

---

## 16. AI limitation

The AI component is trained on synthetic data generated for this project. Its performance therefore does not establish performance on real DeFi activity. The model can produce false positives, false negatives and sensitivity to manipulated features. A risk score should therefore be treated as an uncertain signal, not a guarantee of transaction safety.

---

## 17. Model digest limitation

The SHA-256 digest stored by the contract provides an immutable identifier for the model artifact associated with a signal. **It does not authenticate an off-chain fact by itself.** It cannot prove that the model was trustworthy, that the model was executed correctly, that the off-chain input was genuine, or that the published score was honest. Those require additional controls outside the contract, such as trusted execution, signed attestations, reproducible execution records, multiple independent oracles, or other verification mechanisms.

---

## 18. Screenshots and report

The `screenshots/` directory contains captured evidence for:

1. Low-risk → APPROVED
2. High-risk → BLOCKED
3. Unauthorized oracle → REJECTED
4. Circuit breaker paused → REJECTED
5. Audit log
6. TTL configuration at publication
7. Recorded Hardhat scenario evidence covering expiry, model-version change and false positive

Rebuild the report with:

```powershell
cd report
python generate_report.py
```

The report includes the required problem statement, objectives, syllabus linkage, architecture, actor/permission matrix, algorithms, AI design, contract design, setup, test cases, screenshots, observations, security/privacy/scalability analysis, limitations, conclusion and references.

---

## 19. What is deliberately not built

- Real cryptocurrency or real Ether
- Real lending, borrowing or trading
- Wallet custody
- Mainnet/public-testnet deployment
- Real financial recommendations
- Large neural network
- Claim that a model digest proves off-chain truth

