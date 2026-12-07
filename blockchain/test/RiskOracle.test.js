const { expect } = require("chai");
const { ethers } = require("hardhat");
const { time } = require("@nomicfoundation/hardhat-network-helpers");

const MAX_SCORE = 10000n;
const THRESHOLD = 7000n; // score >= 7000 (0.70) => BLOCK

function toScore(riskProbability) {
  return BigInt(Math.round(riskProbability * 10000));
}

function subjectAction(subjectId, actionId) {
  return ethers.keccak256(ethers.toUtf8Bytes(`${subjectId}:${actionId}`));
}

function digest(hexLike) {
  // pad/normalize an arbitrary short hex-ish string into a bytes32 model digest
  return ethers.keccak256(ethers.toUtf8Bytes(hexLike));
}

describe("RiskOracleCircuitBreaker", function () {
  let contract, admin, oracle, attacker, otherOracle;

  beforeEach(async function () {
    [admin, oracle, attacker, otherOracle] = await ethers.getSigners();

    const Factory = await ethers.getContractFactory("RiskOracleCircuitBreaker");
    contract = await Factory.connect(admin).deploy(oracle.address, THRESHOLD);
    await contract.waitForDeployment();
  });

  describe("Deployment", function () {
    it("sets admin, oracle, and threshold correctly", async function () {
      expect(await contract.admin()).to.equal(admin.address);
      expect(await contract.oracle()).to.equal(oracle.address);
      expect(await contract.riskThreshold()).to.equal(THRESHOLD);
      expect(await contract.paused()).to.equal(false);
    });
  });

  describe("Scenario 1 - Approve a low-risk simulated action", function () {
    it("approves when score is below threshold and signal is fresh", async function () {
      const id = subjectAction("wallet_A", "swap_1");
      const expiry = (await time.latest()) + 600;

      await contract.connect(oracle).publishRiskSignal(id, toScore(0.21), digest("model_v1"), expiry);

      const decision = await contract.previewDecision(id);
      expect(decision).to.equal(0); // APPROVED

      await expect(contract.evaluateAction(id))
        .to.emit(contract, "ActionEvaluated")
        .withArgs(id, toScore(0.21), digest("model_v1"), 0);
    });
  });

  describe("Scenario 2 - Block a high-risk simulated action", function () {
    it("blocks when score is at/above threshold and signal is fresh", async function () {
      const id = subjectAction("wallet_B", "swap_2");
      const expiry = (await time.latest()) + 600;

      await contract.connect(oracle).publishRiskSignal(id, toScore(0.92), digest("model_v1"), expiry);

      const decision = await contract.previewDecision(id);
      expect(decision).to.equal(1); // BLOCKED

      await expect(contract.evaluateAction(id))
        .to.emit(contract, "ActionEvaluated")
        .withArgs(id, toScore(0.92), digest("model_v1"), 1);
    });
  });

  describe("Scenario 3 - Reject an unauthorized oracle update", function () {
    it("reverts when a non-oracle address tries to publish a signal", async function () {
      const id = subjectAction("wallet_C", "swap_3");
      const expiry = (await time.latest()) + 600;

      await expect(
        contract.connect(attacker).publishRiskSignal(id, toScore(0.5), digest("model_v1"), expiry)
      ).to.be.revertedWithCustomError(contract, "UnauthorizedOracle");
    });
  });

  describe("Scenario 4 - Reject an expired signal", function () {
    it("rejects an action once the published signal has expired", async function () {
      const id = subjectAction("wallet_D", "swap_4");
      const expiry = (await time.latest()) + 10; // short-lived on purpose

      await contract.connect(oracle).publishRiskSignal(id, toScore(0.25), digest("model_v1"), expiry);

      // low risk score, so it WOULD be approved if fresh
      expect(await contract.previewDecision(id)).to.equal(0); // APPROVED while fresh

      await time.increase(20); // move past expiry

      expect(await contract.previewDecision(id)).to.equal(2); // REJECTED once stale

      await expect(contract.evaluateAction(id))
        .to.emit(contract, "ActionEvaluated")
        .withArgs(id, toScore(0.25), digest("model_v1"), 2);
    });

    it("rejects an action for which no signal was ever published", async function () {
      const id = subjectAction("wallet_E", "swap_5");
      expect(await contract.previewDecision(id)).to.equal(2); // REJECTED, missing
    });
  });

  describe("Scenario 5 - Model version change reflected in audit record", function () {
    it("shows both model versions in the audit trail for the same subject/action", async function () {
      const id = subjectAction("wallet_F", "swap_6");
      const expiry1 = (await time.latest()) + 600;

      await contract.connect(oracle).publishRiskSignal(id, toScore(0.31), digest("model_v1"), expiry1);
      await contract.evaluateAction(id);

      const expiry2 = (await time.latest()) + 600;
      await contract.connect(oracle).publishRiskSignal(id, toScore(0.44), digest("model_v2"), expiry2);
      await contract.evaluateAction(id);

      const len = await contract.getAuditTrailLength(id);
      expect(len).to.equal(2n);

      const entry0 = await contract.getAuditEntry(id, 0);
      const entry1 = await contract.getAuditEntry(id, 1);

      expect(entry0.modelDigest).to.equal(digest("model_v1"));
      expect(entry0.score).to.equal(toScore(0.31));

      expect(entry1.modelDigest).to.equal(digest("model_v2"));
      expect(entry1.score).to.equal(toScore(0.44));
    });
  });

  describe("Validation and bounds", function () {
    it("reverts if oracle tries to publish a score above MAX_SCORE", async function () {
      const id = subjectAction("wallet_G", "swap_7");
      const expiry = (await time.latest()) + 600;
      await expect(
        contract.connect(oracle).publishRiskSignal(id, MAX_SCORE + 1n, digest("model_v1"), expiry)
      ).to.be.revertedWithCustomError(contract, "ScoreOutOfBounds");
    });

    it("reverts if oracle tries to publish an already-expired timestamp", async function () {
      const id = subjectAction("wallet_H", "swap_8");
      const pastExpiry = (await time.latest()) - 5;
      await expect(
        contract.connect(oracle).publishRiskSignal(id, toScore(0.4), digest("model_v1"), pastExpiry)
      ).to.be.revertedWithCustomError(contract, "ExpiryNotInFuture");
    });
  });

  describe("Circuit breaker", function () {
    it("rejects ALL actions while paused, regardless of score", async function () {
      const id = subjectAction("wallet_I", "swap_9");
      const expiry = (await time.latest()) + 600;
      await contract.connect(oracle).publishRiskSignal(id, toScore(0.1), digest("model_v1"), expiry);

      expect(await contract.previewDecision(id)).to.equal(0); // APPROVED normally

      await contract.connect(admin).pause();
      expect(await contract.paused()).to.equal(true);

      expect(await contract.previewDecision(id)).to.equal(2); // REJECTED while paused

      await contract.connect(admin).unpause();
      expect(await contract.previewDecision(id)).to.equal(0); // back to normal
    });

    it("reverts if a non-admin tries to pause", async function () {
      await expect(contract.connect(attacker).pause()).to.be.revertedWithCustomError(
        contract,
        "UnauthorizedAdmin"
      );
    });
  });

  describe("Admin role management", function () {
    it("allows admin to rotate the oracle address", async function () {
      await expect(contract.connect(admin).updateOracle(otherOracle.address))
        .to.emit(contract, "OracleUpdated")
        .withArgs(oracle.address, otherOracle.address);

      expect(await contract.oracle()).to.equal(otherOracle.address);

      // old oracle can no longer publish
      const id = subjectAction("wallet_J", "swap_10");
      const expiry = (await time.latest()) + 600;
      await expect(
        contract.connect(oracle).publishRiskSignal(id, toScore(0.2), digest("model_v1"), expiry)
      ).to.be.revertedWithCustomError(contract, "UnauthorizedOracle");

      // new oracle can
      await expect(
        contract.connect(otherOracle).publishRiskSignal(id, toScore(0.2), digest("model_v1"), expiry)
      ).to.emit(contract, "RiskSignalPublished");
    });

    it("allows admin to update the risk threshold", async function () {
      await expect(contract.connect(admin).updateThreshold(5000n))
        .to.emit(contract, "ThresholdUpdated")
        .withArgs(THRESHOLD, 5000n);
      expect(await contract.riskThreshold()).to.equal(5000n);
    });
  });

  describe("False positive scenario (policy correctness under model error)", function () {
    it("BLOCKs a legitimate action when the AI incorrectly scores it as high risk -- policy still behaves correctly", async function () {
      const id = subjectAction("wallet_K_legit", "swap_11");
      const expiry = (await time.latest()) + 600;

      // Ground truth: this action is actually legitimate (low risk).
      // But the AI model mis-predicted HIGH RISK (0.87) -- a false positive.
      await contract.connect(oracle).publishRiskSignal(id, toScore(0.87), digest("model_v1"), expiry);

      const decision = await contract.previewDecision(id);
      expect(decision).to.equal(1); // BLOCKED

      // The contract behaved exactly as designed given the input it received.
      // The error originated off-chain, in the AI prediction, not on-chain.
    });
  });
});
