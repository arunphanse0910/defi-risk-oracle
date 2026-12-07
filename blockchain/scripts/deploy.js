// Deploys RiskOracleCircuitBreaker to whichever network Hardhat is pointed
// at (defaults to a local in-memory/dev chain -- never mainnet in this
// project). account[0] becomes admin (deployer), account[1] becomes the
// authorized oracle.

const { ethers } = require("hardhat");
const fs = require("fs");
const path = require("path");

const RISK_THRESHOLD = 7000n; // score >= 7000 (risk_probability 0.70) => BLOCK

async function main() {
  const [admin, oracle] = await ethers.getSigners();

  console.log("Deploying with admin:", admin.address);
  console.log("Authorized oracle:  ", oracle.address);
  console.log("Risk threshold:     ", RISK_THRESHOLD.toString(), "(0.70)");

  const Factory = await ethers.getContractFactory("RiskOracleCircuitBreaker");
  const contract = await Factory.connect(admin).deploy(oracle.address, RISK_THRESHOLD);
  await contract.waitForDeployment();

  const address = await contract.getAddress();
  console.log("\nRiskOracleCircuitBreaker deployed to:", address);

  const deploymentInfo = {
    address,
    admin: admin.address,
    oracle: oracle.address,
    riskThreshold: RISK_THRESHOLD.toString(),
    deployedAt: new Date().toISOString(),
  };

  const outPath = path.join(__dirname, "..", "..", "experiments", "results", "deployment_info.json");
  fs.writeFileSync(outPath, JSON.stringify(deploymentInfo, null, 2));
  console.log("Deployment info saved to", outPath);

  // Also drop the address into the oracle config for convenience
  const oracleConfigPath = path.join(__dirname, "..", "..", "oracle", "oracle_config.json");
  const oracleConfig = JSON.parse(fs.readFileSync(oracleConfigPath, "utf8"));
  oracleConfig.contract_address = address;
  fs.writeFileSync(oracleConfigPath, JSON.stringify(oracleConfig, null, 2));
  console.log("oracle_config.json contract_address updated.");
}

main().catch((error) => {
  console.error(error);
  process.exitCode = 1;
});
