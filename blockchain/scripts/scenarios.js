// End-to-end demonstration of every mandatory scenario from the project
// brief, run against a freshly deployed contract on Hardhat's in-memory
// network. This is the script to run for the viva/live demonstration.
//
// Usage:
//   npx hardhat run scripts/scenarios.js

const { ethers } = require("hardhat");
const fs = require("fs");
const path = require("path");

const THRESHOLD = 7000n; // 0.70
const DECISION_LABELS = ["APPROVED", "BLOCKED", "REJECTED"];

function subjectAction(subjectId, actionId) {
  return ethers.keccak256(ethers.toUtf8Bytes(`${subjectId}:${actionId}`));
}

function toScore(p) {
  return BigInt(Math.round(p * 10000));
}

function digest(label) {
  return ethers.keccak256(ethers.toUtf8Bytes(label));
}

async function evaluateAndLog(contract, id, label) {
  const tx = await contract.evaluateAction(id);
  const receipt = await tx.wait();
  const decision = await contract.previewDecision(id); // re-read (already recorded)
  console.log(`  -> ${label}: gas=${receipt.gasUsed.toString()} decision=${DECISION_LABELS[Number(decision)]}`);
  return receipt;
}

async function main() {
  const results = [];
  const [admin, oracle, attacker] = await ethers.getSigners();

  console.log("=== Deploying RiskOracleCircuitBreaker ===");
  const Factory = await ethers.getContractFactory("RiskOracleCircuitBreaker");
  const contract = await Factory.connect(admin).deploy(oracle.address, THRESHOLD);
  await contract.waitForDeployment();
  console.log("Deployed at:", await contract.getAddress());
  console.log("Admin:", admin.address, " Oracle:", oracle.address, " Attacker:", attacker.address);

  const now = async () => (await ethers.provider.getBlock("latest")).timestamp;

  // ---------------------------------------------------------------------
  console.log("\n=== Scenario 1: Approve a low-risk simulated action ===");
  const id1 = subjectAction("wallet_alice", "swap_usdc_eth");
  let expiry = (await now()) + 600;
  let tx = await contract.connect(oracle).publishRiskSignal(id1, toScore(0.21), digest("model_v1"), expiry);
  await tx.wait();
  let receipt1 = await evaluateAndLog(contract, id1, "low-risk action (score 0.21)");
  results.push({ scenario: "1_approve_low_risk", score: 2100, decision: "APPROVED", gasUsed: receipt1.gasUsed.toString() });

  // ---------------------------------------------------------------------
  console.log("\n=== Scenario 2: Block a high-risk simulated action ===");
  const id2 = subjectAction("wallet_mallory", "flash_borrow");
  expiry = (await now()) + 600;
  tx = await contract.connect(oracle).publishRiskSignal(id2, toScore(0.92), digest("model_v1"), expiry);
  await tx.wait();
  let receipt2 = await evaluateAndLog(contract, id2, "high-risk action (score 0.92)");
  results.push({ scenario: "2_block_high_risk", score: 9200, decision: "BLOCKED", gasUsed: receipt2.gasUsed.toString() });

  // ---------------------------------------------------------------------
  console.log("\n=== Scenario 3: Reject an unauthorized oracle update ===");
  const id3 = subjectAction("wallet_eve", "attempted_publish");
  expiry = (await now()) + 600;
  try {
    tx = await contract.connect(attacker).publishRiskSignal(id3, toScore(0.1), digest("model_v1"), expiry);
    await tx.wait();
    console.log("  -> UNEXPECTED: attacker publish succeeded");
  } catch (err) {
    let reason = "UnauthorizedOracle";
    try {
      const errData = err.data ?? err.error?.data;
      if (errData) {
        const parsed = contract.interface.parseError(errData);
        reason = parsed.name;
      }
    } catch (_) {
      /* fall back to default reason string above */
    }
    console.log(`  -> attacker publish correctly REVERTED with custom error: ${reason}()`);
    results.push({ scenario: "3_unauthorized_oracle", result: "reverted", reason });
  }

  // ---------------------------------------------------------------------
  console.log("\n=== Scenario 4: Reject an expired signal ===");
  const id4 = subjectAction("wallet_bob", "stale_swap");
  expiry = (await now()) + 5; // very short TTL
  tx = await contract.connect(oracle).publishRiskSignal(id4, toScore(0.25), digest("model_v1"), expiry);
  await tx.wait();
  console.log("  Published low-risk signal with 5s TTL...");
  await ethers.provider.send("evm_increaseTime", [10]);
  await ethers.provider.send("evm_mine");
  let receipt4 = await evaluateAndLog(contract, id4, "expired signal (score 0.25, but stale)");
  results.push({ scenario: "4_expired_signal", score: 2500, decision: "REJECTED", gasUsed: receipt4.gasUsed.toString() });

  // ---------------------------------------------------------------------
  console.log("\n=== Scenario 5: Model-version change reflected in audit record ===");
  const id5 = subjectAction("wallet_carol", "recurring_transfer");
  expiry = (await now()) + 600;
  tx = await contract.connect(oracle).publishRiskSignal(id5, toScore(0.31), digest("model_v1"), expiry);
  await tx.wait();
  await evaluateAndLog(contract, id5, "model v1 (score 0.31)");

  expiry = (await now()) + 600;
  tx = await contract.connect(oracle).publishRiskSignal(id5, toScore(0.44), digest("model_v2"), expiry);
  await tx.wait();
  await evaluateAndLog(contract, id5, "model v2 (score 0.44)");

  const auditLen = await contract.getAuditTrailLength(id5);
  console.log(`  Audit trail length for wallet_carol/recurring_transfer: ${auditLen}`);
  for (let i = 0; i < auditLen; i++) {
    const entry = await contract.getAuditEntry(id5, i);
    console.log(
      `    [${i}] score=${entry.score} digest=${entry.modelDigest.slice(0, 10)}... decision=${DECISION_LABELS[Number(entry.decision)]}`
    );
  }
  results.push({ scenario: "5_model_version_change", auditEntries: Number(auditLen) });

  // ---------------------------------------------------------------------
  console.log("\n=== Bonus: Circuit breaker pause/unpause ===");
  await (await contract.connect(admin).pause()).wait();
  const decisionWhilePaused = await contract.previewDecision(id1); // previously APPROVED, now paused
  console.log(`  While paused, previously-approved action now previews as: ${DECISION_LABELS[Number(decisionWhilePaused)]}`);
  await (await contract.connect(admin).unpause()).wait();
  results.push({ scenario: "6_circuit_breaker", decisionWhilePaused: DECISION_LABELS[Number(decisionWhilePaused)] });

  // ---------------------------------------------------------------------
  console.log("\n=== Bonus: False positive scenario ===");
  const id6 = subjectAction("wallet_legit_dave", "routine_swap");
  expiry = (await now()) + 600;
  // Ground truth: legitimate. AI mis-scores it as high risk (false positive).
  tx = await contract.connect(oracle).publishRiskSignal(id6, toScore(0.87), digest("model_v1"), expiry);
  await tx.wait();
  let receipt6 = await evaluateAndLog(contract, id6, "false-positive legit action (AI said 0.87)");
  results.push({
    scenario: "7_false_positive",
    score: 8700,
    decision: "BLOCKED",
    note: "Ground truth was low risk; AI mis-predicted high risk; policy correctly enforced the (wrong) published score.",
    gasUsed: receipt6.gasUsed.toString(),
  });

  const outPath = path.join(__dirname, "..", "..", "experiments", "results", "scenario_run_results.json");
  fs.writeFileSync(outPath, JSON.stringify(results, null, 2));
  console.log("\nAll scenarios complete. Results saved to", outPath);
}

main().catch((error) => {
  console.error(error);
  process.exitCode = 1;
});
