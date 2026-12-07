// Publishes one risk signal to an already-deployed contract. Intended for
// quick manual demoing from the Hardhat console/scripts without going
// through the Python oracle_client.py. Score is passed in directly here
// (already computed off-chain) to keep this script dependency-free.
//
// Usage:
//   npx hardhat run scripts/publish_signal.js --network localhost
// (edit the CONFIG block below before running)

const { ethers } = require("hardhat");

const CONFIG = {
  contractAddress: "REPLACE_WITH_DEPLOYED_ADDRESS",
  subjectId: "wallet_demo",
  actionId: "swap",
  riskProbability: 0.21, // off-chain AI output, e.g. from inference.py
  modelDigestHex: "0000000000000000000000000000000000000000000000000000000000000000", // 32-byte hex, no 0x
  ttlSeconds: 600,
};

function toOnChainScore(riskProbability) {
  return BigInt(Math.round(riskProbability * 10000));
}

async function main() {
  const [, oracle] = await ethers.getSigners();
  const contract = await ethers.getContractAt(
    "RiskOracleCircuitBreaker",
    CONFIG.contractAddress,
    oracle
  );

  const subjectActionId = ethers.keccak256(
    ethers.toUtf8Bytes(`${CONFIG.subjectId}:${CONFIG.actionId}`)
  );
  const modelDigest = "0x" + CONFIG.modelDigestHex.padStart(64, "0").slice(-64);
  const score = toOnChainScore(CONFIG.riskProbability);
  const expiry = Math.floor(Date.now() / 1000) + CONFIG.ttlSeconds;

  const tx = await contract.publishRiskSignal(subjectActionId, score, modelDigest, expiry);
  const receipt = await tx.wait();

  console.log("subjectActionId:", subjectActionId);
  console.log("score (0-10000):", score.toString());
  console.log("expiry (unix):  ", expiry);
  console.log("tx hash:        ", receipt.hash);
  console.log("gas used:       ", receipt.gasUsed.toString());

  const decision = await contract.previewDecision(subjectActionId);
  const labels = ["APPROVED", "BLOCKED", "REJECTED"];
  console.log("policy decision:", labels[Number(decision)]);
}

main().catch((error) => {
  console.error(error);
  process.exitCode = 1;
});
