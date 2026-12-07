# Submission Screenshot Evidence

These files are captured evidence from the local Streamlit demonstration and recorded Hardhat scenario run.

1. `01_low_risk_approved.png` — low-risk action approved.
2. `02_high_risk_blocked.png` — high-risk action blocked.
3. `03_unauthorized_oracle_rejected.png` — unauthorized oracle rejected.
4. `04_circuit_breaker_paused_rejected.png` — paused circuit breaker rejects an otherwise low-risk action.
5. `05_audit_log_high_risk.png` — audit log containing approval/block decisions.
6. `06_ttl_valid_at_publication.png` — five-second TTL shown as valid immediately after publication; the actual expired-signal rejection is demonstrated by the Hardhat scenario.
7. `07_hardhat_scenario_evidence.png` — recorded terminal evidence covering expiry, model-version change and false-positive behavior.

The dashboard images are visualization evidence. The authoritative on-chain evidence is the Hardhat scenario transcript and Python oracle transaction records.
