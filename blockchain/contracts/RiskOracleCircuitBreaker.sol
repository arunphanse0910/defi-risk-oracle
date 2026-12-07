// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

/**
 * @title RiskOracleCircuitBreaker
 * @notice Sandbox / academic-demo contract. NOT connected to any real funds,
 *         lending, borrowing, trading, or custody. It only records simulated
 *         risk signals from an authorized off-chain AI oracle and applies a
 *         deterministic on-chain policy (approve / block / reject) to
 *         simulated actions.
 *
 * Design principle this project is built around:
 *   AI        = uncertain, probabilistic, OFF-CHAIN risk prediction.
 *   Blockchain = deterministic, auditable, ON-CHAIN policy enforcement.
 * The contract never trusts the AI's *correctness* -- it only trusts that a
 * signal came from the authorized oracle, is unexpired, and is in bounds.
 */
contract RiskOracleCircuitBreaker {
    // ---------------------------------------------------------------------
    // Types
    // ---------------------------------------------------------------------

    struct RiskSignal {
        uint256 score;        // 0-10000, i.e. risk_probability * 10000
        bytes32 modelDigest;  // SHA-256 digest of the off-chain model artifact
        uint256 publishedAt;  // block.timestamp at publication
        uint256 expiresAt;    // block.timestamp after which the signal is stale
        bool exists;
    }

    enum Decision {
        APPROVED,
        BLOCKED,
        REJECTED
    }

    // ---------------------------------------------------------------------
    // Constants / config
    // ---------------------------------------------------------------------

    uint256 public constant MAX_SCORE = 10000; // represents risk_probability = 1.00

    address public admin;
    address public oracle;
    uint256 public riskThreshold; // score >= riskThreshold => BLOCK
    bool public paused;

    // subjectActionId => latest published signal
    mapping(bytes32 => RiskSignal) public signals;

    // simple audit trail: subjectActionId => array of evaluated decisions
    struct AuditEntry {
        uint256 score;
        bytes32 modelDigest;
        uint256 timestamp;
        Decision decision;
    }
    mapping(bytes32 => AuditEntry[]) private auditTrail;

    // ---------------------------------------------------------------------
    // Events (audit requirement)
    // ---------------------------------------------------------------------

    event RiskSignalPublished(
        bytes32 indexed subjectActionId,
        uint256 score,
        bytes32 modelDigest,
        uint256 publishedAt,
        uint256 expiresAt
    );

    event ActionEvaluated(
        bytes32 indexed subjectActionId,
        uint256 score,
        bytes32 modelDigest,
        Decision decision
    );

    event OracleUpdated(address indexed oldOracle, address indexed newOracle);
    event ThresholdUpdated(uint256 oldThreshold, uint256 newThreshold);
    event PolicyPaused(address indexed account);
    event PolicyUnpaused(address indexed account);
    event AdminTransferred(address indexed oldAdmin, address indexed newAdmin);

    // ---------------------------------------------------------------------
    // Errors
    // ---------------------------------------------------------------------

    error UnauthorizedOracle();
    error UnauthorizedAdmin();
    error ScoreOutOfBounds();
    error ExpiryNotInFuture();
    error ContractPaused();
    error ZeroAddress();

    // ---------------------------------------------------------------------
    // Modifiers
    // ---------------------------------------------------------------------

    modifier onlyOracle() {
        if (msg.sender != oracle) revert UnauthorizedOracle();
        _;
    }

    modifier onlyAdmin() {
        if (msg.sender != admin) revert UnauthorizedAdmin();
        _;
    }

    // ---------------------------------------------------------------------
    // Constructor
    // ---------------------------------------------------------------------

    constructor(address _oracle, uint256 _riskThreshold) {
        if (_oracle == address(0)) revert ZeroAddress();
        if (_riskThreshold > MAX_SCORE) revert ScoreOutOfBounds();

        admin = msg.sender;
        oracle = _oracle;
        riskThreshold = _riskThreshold;
        paused = false;
    }

    // ---------------------------------------------------------------------
    // Oracle: score publication
    // ---------------------------------------------------------------------

    /**
     * @notice Publish a bounded, versioned risk signal for a subject/action.
     * @param subjectActionId keccak256(subjectId, actionId) or similar -- keeps
     *        raw subject identifiers off-chain, minimizing published information.
     * @param score risk score in [0, MAX_SCORE], i.e. risk_probability * 10000.
     * @param modelDigest SHA-256 digest of the off-chain model that produced the score.
     * @param expiresAt unix timestamp after which this signal is considered stale.
     */
    function publishRiskSignal(
        bytes32 subjectActionId,
        uint256 score,
        bytes32 modelDigest,
        uint256 expiresAt
    ) external onlyOracle {
        if (score > MAX_SCORE) revert ScoreOutOfBounds();
        if (expiresAt <= block.timestamp) revert ExpiryNotInFuture();

        signals[subjectActionId] = RiskSignal({
            score: score,
            modelDigest: modelDigest,
            publishedAt: block.timestamp,
            expiresAt: expiresAt,
            exists: true
        });

        emit RiskSignalPublished(subjectActionId, score, modelDigest, block.timestamp, expiresAt);
    }

    // ---------------------------------------------------------------------
    // Deterministic policy engine
    // ---------------------------------------------------------------------

    /**
     * @notice Evaluate whether a simulated action should be approved, blocked,
     *         or rejected. This function is pure deterministic policy logic:
     *         it never calls the AI, it only reads the most recently published
     *         (authorized) signal for this subjectActionId.
     */
    function evaluateAction(bytes32 subjectActionId) external returns (Decision) {
        Decision decision;
        RiskSignal memory sig = signals[subjectActionId];

        if (paused) {
            decision = Decision.REJECTED;
        } else if (!sig.exists) {
            decision = Decision.REJECTED;
        } else if (block.timestamp > sig.expiresAt) {
            decision = Decision.REJECTED;
        } else if (sig.score >= riskThreshold) {
            decision = Decision.BLOCKED;
        } else {
            decision = Decision.APPROVED;
        }

        auditTrail[subjectActionId].push(
            AuditEntry({
                score: sig.score,
                modelDigest: sig.modelDigest,
                timestamp: block.timestamp,
                decision: decision
            })
        );

        emit ActionEvaluated(subjectActionId, sig.score, sig.modelDigest, decision);
        return decision;
    }

    /// @notice Read-only version of evaluateAction for UI/dashboard use (no event, no audit write).
    function previewDecision(bytes32 subjectActionId) external view returns (Decision) {
        RiskSignal memory sig = signals[subjectActionId];

        if (paused) return Decision.REJECTED;
        if (!sig.exists) return Decision.REJECTED;
        if (block.timestamp > sig.expiresAt) return Decision.REJECTED;
        if (sig.score >= riskThreshold) return Decision.BLOCKED;
        return Decision.APPROVED;
    }

    function getAuditTrailLength(bytes32 subjectActionId) external view returns (uint256) {
        return auditTrail[subjectActionId].length;
    }

    function getAuditEntry(bytes32 subjectActionId, uint256 index)
        external
        view
        returns (uint256 score, bytes32 modelDigest, uint256 timestamp, Decision decision)
    {
        AuditEntry memory entry = auditTrail[subjectActionId][index];
        return (entry.score, entry.modelDigest, entry.timestamp, entry.decision);
    }

    // ---------------------------------------------------------------------
    // Circuit breaker / access control (admin only)
    // ---------------------------------------------------------------------

    function pause() external onlyAdmin {
        paused = true;
        emit PolicyPaused(msg.sender);
    }

    function unpause() external onlyAdmin {
        paused = false;
        emit PolicyUnpaused(msg.sender);
    }

    function updateOracle(address newOracle) external onlyAdmin {
        if (newOracle == address(0)) revert ZeroAddress();
        address old = oracle;
        oracle = newOracle;
        emit OracleUpdated(old, newOracle);
    }

    function updateThreshold(uint256 newThreshold) external onlyAdmin {
        if (newThreshold > MAX_SCORE) revert ScoreOutOfBounds();
        uint256 old = riskThreshold;
        riskThreshold = newThreshold;
        emit ThresholdUpdated(old, newThreshold);
    }

    function transferAdmin(address newAdmin) external onlyAdmin {
        if (newAdmin == address(0)) revert ZeroAddress();
        address old = admin;
        admin = newAdmin;
        emit AdminTransferred(old, newAdmin);
    }
}
