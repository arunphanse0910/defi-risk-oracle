// Measures gas usage for each of the contract's core state-changing
// operations in isolation, and writes both a JSON and a Markdown table
// to experiments/results/. Run with the Hardhat in-memory network.
//
// Usage:
//   npx hardhat run scripts/gas_analysis.js

const { ethers } = require("hardhat");
const fs = require("fs");
const path = require("path");

const THRESHOLD = 7000n;

function subjectAction(subjectId, actionId) {
  return ethers.keccak256(ethers.toUtf8Bytes(`${subjectId}:${actionId}`));
}
function toScore(p) {
  return BigInt(Math.round(p * 10000));
}
function digest(label) {
  return ethers.keccak256(ethers.toUtf8Bytes(label));
}

async function gasOf(txPromise) {
  const tx = await txPromise;
  const receipt = await tx.wait();
  return receipt.gasUsed;
}

async function main() {
  const [admin, oracle, other] = await ethers.getSigners();
  const Factory = await ethers.getContractFactory("RiskOracleCircuitBreaker");

  // Measure deployment gas separately
  const deployTx = await Factory.connect(admin).getDeployTransaction(oracle.address, THRESHOLD);
  const deployGasEstimate = await ethers.provider.estimateGas({ ...deployTx, from: admin.address });

  const contract = await Factory.connect(admin).deploy(oracle.address, THRESHOLD);
  await contract.waitForDeployment();
  const deployReceipt = await contract.deploymentTransaction().wait();

  const now = async () => (await ethers.provider.getBlock("latest")).timestamp;
  const results = {};

  // publishRiskSignal - first write for a given key (cold storage slot)
  const idA = subjectAction("gas_wallet_A", "action");
  let expiry = (await now()) + 600;
  results.publishRiskSignal_first_write = Number(
    await gasOf(contract.connect(oracle).publishRiskSignal(idA, toScore(0.3), digest("v1"), expiry))
  );

  // publishRiskSignal - overwrite of an existing key (warm storage slot)
  expiry = (await now()) + 600;
  results.publishRiskSignal_overwrite = Number(
    await gasOf(contract.connect(oracle).publishRiskSignal(idA, toScore(0.5), digest("v2"), expiry))
  );

  // evaluateAction - approve path
  results.evaluateAction_approve = Number(await gasOf(contract.evaluateAction(idA)));

  // evaluateAction - block path (new key, high score)
  const idB = subjectAction("gas_wallet_B", "action");
  expiry = (await now()) + 600;
  await (await contract.connect(oracle).publishRiskSignal(idB, toScore(0.95), digest("v1"), expiry)).wait();
  results.evaluateAction_block = Number(await gasOf(contract.evaluateAction(idB)));

  // evaluateAction - reject path (missing signal, new key)
  const idC = subjectAction("gas_wallet_C", "action");
  results.evaluateAction_reject_missing = Number(await gasOf(contract.evaluateAction(idC)));

  // pause / unpause
  results.pause = Number(await gasOf(contract.connect(admin).pause()));
  results.unpause = Number(await gasOf(contract.connect(admin).unpause()));

  // updateOracle
  results.updateOracle = Number(await gasOf(contract.connect(admin).updateOracle(other.address)));

  // updateThreshold
  results.updateThreshold = Number(await gasOf(contract.connect(admin).updateThreshold(6000n)));

  results.deployment_actual = Number(deployReceipt.gasUsed);
  results.deployment_estimate = Number(deployGasEstimate);

  const outJson = path.join(__dirname, "..", "..", "experiments", "results", "gas_analysis.json");
  fs.writeFileSync(outJson, JSON.stringify(results, null, 2));

  const rows = [
    ["Deployment", results.deployment_actual],
    ["Publish signal (first write)", results.publishRiskSignal_first_write],
    ["Publish signal (overwrite)", results.publishRiskSignal_overwrite],
    ["Evaluate action -> APPROVE", results.evaluateAction_approve],
    ["Evaluate action -> BLOCK", results.evaluateAction_block],
    ["Evaluate action -> REJECT (missing signal)", results.evaluateAction_reject_missing],
    ["Pause", results.pause],
    ["Unpause", results.unpause],
    ["Update oracle", results.updateOracle],
    ["Update threshold", results.updateThreshold],
  ];

  let md = "| Operation | Gas Used |\n|---|---|\n";
  for (const [name, gas] of rows) {
    md += `| ${name} | ${gas.toLocaleString()} |\n`;
  }

  const outMd = path.join(__dirname, "..", "..", "experiments", "results", "gas_analysis.md");
  fs.writeFileSync(outMd, md);

  console.log(md);
  console.log(`\nSaved -> ${outJson}\nSaved -> ${outMd}`);
}

main().catch((error) => {
  console.error(error);
  process.exitCode = 1;
});
