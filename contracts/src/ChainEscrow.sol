// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import {IERC20} from "@openzeppelin/contracts/token/ERC20/IERC20.sol";
import {SafeERC20} from "@openzeppelin/contracts/token/ERC20/utils/SafeERC20.sol";
import {ReentrancyGuard} from "@openzeppelin/contracts/utils/ReentrancyGuard.sol";

contract ChainEscrow is ReentrancyGuard {
    using SafeERC20 for IERC20;

    enum EscrowStatus { Created, Funded, Active, Completed, Disputed, Refunded, Cancelled }
    enum MilestoneStatus { Pending, Submitted, Approved, Released, Disputed }

    struct Milestone {
        uint256 amount;
        MilestoneStatus status;
    }

    struct Escrow {
        address client;
        address freelancer;
        address arbitrator;
        IERC20 token;
        uint256 totalAmount;
        uint256 fundedAmount;
        uint256 releasedAmount;
        EscrowStatus status;
        Milestone[] milestones;
    }

    mapping(uint256 => Escrow) public escrows;
    uint256 public nextEscrowId;

    event EscrowCreated(uint256 indexed escrowId, address indexed client, address indexed freelancer, uint256 amount);
    event EscrowFunded(uint256 indexed escrowId, uint256 amount);
    event MilestoneSubmitted(uint256 indexed escrowId, uint256 indexed milestoneIndex);
    event MilestoneApproved(uint256 indexed escrowId, uint256 indexed milestoneIndex);
    event PaymentReleased(uint256 indexed escrowId, uint256 indexed milestoneIndex, uint256 amount);
    event DisputeOpened(uint256 indexed escrowId, uint256 indexed milestoneIndex, address initiator);
    event DisputeResolved(
                uint256 indexed escrowId,
                uint256 indexed milestoneIndex,
                bool releasedToFreelancer,
                uint256 amount
    );
    error NotClient();
    error NotFreelancer();
    error NotArbitrator();
    error NotDisputed();
    error InvalidStatus();
    error InvalidMilestone();
    error InsufficientFunds();

    modifier onlyClient(uint256 escrowId) {
        if (msg.sender != escrows[escrowId].client) revert NotClient();
        _;
    }

    modifier onlyFreelancer(uint256 escrowId) {
        if (msg.sender != escrows[escrowId].freelancer) revert NotFreelancer();
        _;
    }

    function createEscrow(
        address freelancer,
        address arbitrator,
        IERC20 token,
        uint256 totalAmount,
        uint256[] calldata milestoneAmounts
    ) external returns (uint256 escrowId) {
        require(freelancer != address(0) && arbitrator != address(0), "zero addr");
        uint256 sum=0;
        for (uint256 i = 0; i < milestoneAmounts.length; i++) {
            sum += milestoneAmounts[i];
        }
        require(sum == totalAmount, "milestone sum mismatch");

        escrowId = nextEscrowId++;
        Escrow storage e = escrows[escrowId];
        e.client = msg.sender;
        e.freelancer = freelancer;
        e.arbitrator = arbitrator;
        e.token = token;
        e.totalAmount = totalAmount;
        e.status = EscrowStatus.Created;

        for (uint256 i = 0; i < milestoneAmounts.length; i++) {
            e.milestones.push(Milestone({amount: milestoneAmounts[i], status: MilestoneStatus.Pending}));
        }

        emit EscrowCreated(escrowId, msg.sender, freelancer, totalAmount);
    }

    function fundEscrow(uint256 escrowId, uint256 amount) external  nonReentrant onlyClient(escrowId) {
        Escrow storage e = escrows[escrowId];
        if (e.status != EscrowStatus.Created) revert InvalidStatus();
        e.token.safeTransferFrom(msg.sender, address(this), amount);
        e.fundedAmount += amount;
        if (e.fundedAmount >= e.totalAmount) {
            e.status = EscrowStatus.Funded;
        }
        emit EscrowFunded(escrowId, amount);
    }

    function submitMilestone(uint256 escrowId, uint256 milestoneIndex) external onlyFreelancer(escrowId) {
        Escrow storage e = escrows[escrowId];
        if (e.status != EscrowStatus.Funded && e.status != EscrowStatus.Active) revert InvalidStatus();
        if (milestoneIndex >= e.milestones.length) revert InvalidMilestone();
        Milestone storage m = e.milestones[milestoneIndex];
        if (m.status != MilestoneStatus.Pending) revert InvalidStatus();
        m.status = MilestoneStatus.Submitted;
        if (e.status == EscrowStatus.Funded) e.status = EscrowStatus.Active;
        emit MilestoneSubmitted(escrowId, milestoneIndex);
    }

    function approveMilestone(uint256 escrowId, uint256 milestoneIndex) external onlyClient(escrowId) {
        Escrow storage e = escrows[escrowId];
        Milestone storage m = e.milestones[milestoneIndex];
        if (m.status != MilestoneStatus.Submitted) revert InvalidStatus();
        m.status = MilestoneStatus.Approved;
        emit MilestoneApproved(escrowId, milestoneIndex);
    }

    function releasePayment(uint256 escrowId, uint256 milestoneIndex) external nonReentrant {
        Escrow storage e = escrows[escrowId];
        Milestone storage m = e.milestones[milestoneIndex];
        if (m.status != MilestoneStatus.Approved) revert InvalidStatus();
        m.status = MilestoneStatus.Released;
        e.releasedAmount += m.amount;

        e.token.safeTransfer(e.freelancer, m.amount);
        emit PaymentReleased(escrowId, milestoneIndex, m.amount);

        bool allReleased = true;
        for (uint256 i = 0; i < e.milestones.length; i++) {
            if (e.milestones[i].status != MilestoneStatus.Released) { allReleased = false; break; }
        }
        if (allReleased) e.status = EscrowStatus.Completed;
    }

    function resolveDispute(
        uint256 escrowId,
        uint256 milestoneIndex,
        bool releaseToFreelancer
    ) external nonReentrant {
        Escrow storage e = escrows[escrowId];
        if (msg.sender != e.arbitrator) revert NotArbitrator();
        Milestone storage m = e.milestones[milestoneIndex];
        if (m.status != MilestoneStatus.Disputed) revert NotDisputed();

        if (releaseToFreelancer) {
            m.status = MilestoneStatus.Released;
            e.releasedAmount += m.amount;
            e.token.safeTransfer(e.freelancer, m.amount);
        } else {
            // Refund to client
            m.status = MilestoneStatus.Released;
            e.token.safeTransfer(e.client, m.amount);
        }

        // If all milestones are released, the escrow is settled
        bool allSettled = true;
        for (uint256 i = 0; i < e.milestones.length; i++) {
            if (e.milestones[i].status != MilestoneStatus.Released) {
                allSettled = false;
                break;
            }
        }
        if (allSettled) e.status = EscrowStatus.Completed;
        else e.status = EscrowStatus.Active;

        emit DisputeResolved(escrowId, milestoneIndex, releaseToFreelancer, m.amount);
    }

    function openDispute(uint256 escrowId, uint256 milestoneIndex) external {
        Escrow storage e = escrows[escrowId];
        require(msg.sender == e.client || msg.sender == e.freelancer, "not party");
        Milestone storage m = e.milestones[milestoneIndex];
        if (m.status == MilestoneStatus.Released) revert InvalidStatus();
        m.status = MilestoneStatus.Disputed;
        e.status = EscrowStatus.Disputed;
        emit DisputeOpened(escrowId, milestoneIndex, msg.sender);
    }
}