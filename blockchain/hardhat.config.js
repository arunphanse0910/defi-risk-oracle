require("@nomicfoundation/hardhat-toolbox");

/** @type import('hardhat/config').HardhatUserConfig */
module.exports = {
  solidity: {
    version: "0.8.24",
    settings: {
      optimizer: {
        enabled: true,
        runs: 200,
      },
    },
  },
  networks: {
    hardhat: {
      // ephemeral in-memory chain used by `npx hardhat test` / `--no-compile` runs
    },
    localhost: {
      // persistent local dev chain: run `npx hardhat node` first, then point
      // deploy.js / oracle_client.py at this network for interactive demos
      url: "http://127.0.0.1:8545",
    },
  },
  gasReporter: {
    enabled: true,
    currency: "USD",
    noColors: true,
  },
};
