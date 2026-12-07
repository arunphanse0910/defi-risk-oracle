// Manual compilation using the npm "solc" package (pure JS/wasm build,
// installed from the npm registry) because this sandboxed environment's
// network egress does not allow Hardhat's usual download of the native
// solc binary from binaries.soliditylang.org. This script compiles the
// contract and writes a Hardhat-compatible artifact JSON so that
// hardhat-ethers' getContractFactory() and `hardhat test` work normally.

const fs = require("fs");
const path = require("path");
const solc = require("solc");

const CONTRACTS_DIR = path.join(__dirname, "contracts");
const ARTIFACTS_DIR = path.join(__dirname, "artifacts", "contracts");

function findImports(importPath) {
  return { error: "File import callback not supported in this minimal setup: " + importPath };
}

function compileFile(fileName) {
  const fullPath = path.join(CONTRACTS_DIR, fileName);
  const source = fs.readFileSync(fullPath, "utf8");

  const input = {
    language: "Solidity",
    sources: {
      [fileName]: { content: source },
    },
    settings: {
      optimizer: { enabled: true, runs: 200 },
      outputSelection: {
        "*": {
          "*": ["abi", "evm.bytecode.object", "evm.deployedBytecode.object", "evm.methodIdentifiers"],
        },
      },
    },
  };

  const output = JSON.parse(solc.compile(JSON.stringify(input), { import: findImports }));

  let hasError = false;
  if (output.errors) {
    for (const err of output.errors) {
      if (err.severity === "error") {
        hasError = true;
        console.error(err.formattedMessage);
      } else {
        console.warn(err.formattedMessage);
      }
    }
  }
  if (hasError) {
    process.exit(1);
  }

  for (const contractName of Object.keys(output.contracts[fileName])) {
    const contract = output.contracts[fileName][contractName];
    const outDir = path.join(ARTIFACTS_DIR, fileName);
    fs.mkdirSync(outDir, { recursive: true });

    const artifact = {
      _format: "hh-sol-artifact-1",
      contractName: contractName,
      sourceName: fileName,
      abi: contract.abi,
      bytecode: "0x" + contract.evm.bytecode.object,
      deployedBytecode: "0x" + contract.evm.deployedBytecode.object,
      linkReferences: {},
      deployedLinkReferences: {},
    };

    const outPath = path.join(outDir, `${contractName}.json`);
    fs.writeFileSync(outPath, JSON.stringify(artifact, null, 2));
    console.log(`Compiled ${contractName} -> ${outPath}`);

    // Also write a minimal debug file some tooling expects alongside artifacts
    const dbgPath = path.join(outDir, `${contractName}.dbg.json`);
    fs.writeFileSync(
      dbgPath,
      JSON.stringify({ _format: "hh-sol-dbg-1", buildInfo: "../../../build-info/manual.json" }, null, 2)
    );
  }
}

fs.mkdirSync(ARTIFACTS_DIR, { recursive: true });
compileFile("RiskOracleCircuitBreaker.sol");
console.log("\nManual compilation complete.");
