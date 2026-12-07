# Submission Compliance Checklist

## Environment
- [x] Solidity 0.8.24 documented
- [x] Hardhat/local Ethereum-compatible chain documented
- [x] Python/Node runtime versions documented
- [x] Dependencies and installation commands documented
- [x] No real Ether or real financial assets used

## AI evidence
- [x] Synthetic data
- [x] Reproducible training/evaluation pipeline
- [x] Features and preprocessing documented
- [x] Confusion matrix and quality metrics included
- [x] False-positive and false-negative limitations discussed
- [x] Adversarial feature-manipulation example included

## Blockchain evidence
- [x] Complete Solidity source
- [x] Local deployment address/roles recorded
- [x] Successful transactions recorded
- [x] Rejected/reverted transactions recorded
- [x] Events and audit trail documented
- [x] Gas measurements included
- [x] Model digest limitation explicitly stated

## Privacy and safety
- [x] No real sensitive records
- [x] No private keys/passwords/API keys in source package
- [x] On-chain vs off-chain data boundary documented
- [x] Oracle compromise, stale data, false positives and false negatives discussed

## Demonstration
- [x] Low-risk -> APPROVED
- [x] High-risk -> BLOCKED
- [x] Unauthorized oracle -> REJECTED/REVERTED
- [x] Expired signal -> REJECTED
- [x] Model v1/v2 audit record
- [x] Circuit breaker -> REJECTED
- [x] False-positive -> BLOCKED

## Dashboard statement
- [x] Dashboard is explicitly described as an offline simulation/visualization layer
- [x] No claim is made that dashboard decisions are directly submitted on-chain
