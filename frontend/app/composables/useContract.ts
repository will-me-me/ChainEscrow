import { defineStore } from "pinia";

// Minimal ABI — only the functions/events the frontend calls
const ESCROW_ABI = [
  "function createEscrow(address freelancer, address arbitrator, address token, uint256 totalAmount, uint256[] milestoneAmounts) returns (uint256)",
  "function fundEscrow(uint256 escrowId, uint256 amount)",
  "function submitMilestone(uint256 escrowId, uint256 milestoneIndex)",
  "function approveMilestone(uint256 escrowId, uint256 milestoneIndex)",
  "function releasePayment(uint256 escrowId, uint256 milestoneIndex)",
  "function openDispute(uint256 escrowId, uint256 milestoneIndex)",
  "event EscrowCreated(uint256 indexed escrowId, address indexed client, address indexed freelancer, uint256 amount)",
  "event EscrowFunded(uint256 indexed escrowId, uint256 amount)",
  "event PaymentReleased(uint256 indexed escrowId, uint256 indexed milestoneIndex, uint256 amount)",
  "function openDispute(uint256 escrowId, uint256 milestoneIndex)",
  "function resolveDispute(uint256 escrowId, uint256 milestoneIndex, bool releaseToFreelancer)",
  "event DisputeOpened(uint256 indexed escrowId, uint256 indexed milestoneIndex, address initiator)",
  "event DisputeResolved(uint256 indexed escrowId, uint256 indexed milestoneIndex, bool releasedToFreelancer, uint256 amount)",
];

const ERC20_ABI = [
  "function approve(address spender, uint256 amount) returns (bool)",
  "function allowance(address owner, address spender) view returns (uint256)",
];

export const useContract = () => {
  const config = useRuntimeConfig();
  const wallet = useWalletStore();

  const getEth = () => {
    const eth = (window as any).ethereum;
    if (!eth) throw new Error("MetaMask not detected");
    return eth;
  };

  const ensureChain = async () => {
    const eth = getEth();
    const chainIdHex = "0x" + Number(config.public.chainId).toString(16);
    try {
      await eth.request({
        method: "wallet_switchEthereumChain",
        params: [{ chainId: chainIdHex }],
      });
    } catch (err: any) {
      // 4902 = chain not added
      if (err?.code === 4902) {
        await eth.request({
          method: "wallet_addEthereumChain",
          params: [
            {
              chainId: chainIdHex,
              chainName: "Base Sepolia",
              nativeCurrency: { name: "ETH", symbol: "ETH", decimals: 18 },
              rpcUrls: ["https://sepolia.base.org"],
              blockExplorerUrls: ["https://sepolia.basescan.org"],
            },
          ],
        });
      } else {
        throw err;
      }
    }
  };

  const encodeCall = (fnSig: string, args: any[]) => {
    // Lazy-load viem's encoder only when needed
    const { encodeFunctionData, parseAbi } = require("viem");
    return encodeFunctionData({
      abi: parseAbi([fnSig]),
      functionName: fnSig.split("(")[0],
      args,
    });
  };

  const sendTx = async (to: string, data: string) => {
    await ensureChain();
    const eth = getEth();
    const from =
      wallet.address ||
      (await eth.request({ method: "eth_requestAccounts" }))[0];
    const txHash: string = await eth.request({
      method: "eth_sendTransaction",
      params: [{ from, to, data }],
    });
    return txHash;
  };

  /** Create the escrow on-chain. Returns tx hash. */
  const createEscrow = async (params: {
    freelancerAddress: string;
    arbitratorAddress: string;
    tokenAddress: string;
    totalBaseUnits: string;
    milestoneAmountsBaseUnits: string[];
  }) => {
    const data = encodeCall(
      "function createEscrow(address,address,address,uint256,uint256[])",
      [
        params.freelancerAddress,
        params.arbitratorAddress,
        params.tokenAddress,
        BigInt(params.totalBaseUnits),
        params.milestoneAmountsBaseUnits.map((a) => BigInt(a)),
      ]
    );
    return sendTx(config.public.escrowContract as string, data);
  };

  const approveToken = async (
    tokenAddress: string,
    spender: string,
    amountBaseUnits: string
  ) => {
    const data = encodeCall("function approve(address,uint256)", [
      spender,
      BigInt(amountBaseUnits),
    ]);
    return sendTx(tokenAddress, data);
  };

  const fundEscrow = async (escrowId: number, amountBaseUnits: string) => {
    const data = encodeCall("function fundEscrow(uint256,uint256)", [
      BigInt(escrowId),
      BigInt(amountBaseUnits),
    ]);
    return sendTx(config.public.escrowContract as string, data);
  };

  const submitMilestone = async (escrowId: number, index: number) => {
    const data = encodeCall("function submitMilestone(uint256,uint256)", [
      BigInt(escrowId),
      BigInt(index),
    ]);
    return sendTx(config.public.escrowContract as string, data);
  };

  const approveMilestone = async (escrowId: number, index: number) => {
    const data = encodeCall("function approveMilestone(uint256,uint256)", [
      BigInt(escrowId),
      BigInt(index),
    ]);
    return sendTx(config.public.escrowContract as string, data);
  };

  const releasePayment = async (escrowId: number, index: number) => {
    const data = encodeCall("function releasePayment(uint256,uint256)", [
      BigInt(escrowId),
      BigInt(index),
    ]);
    return sendTx(config.public.escrowContract as string, data);
  };

  const openDispute = async (escrowId: number, index: number) => {
    const data = encodeCall("function openDispute(uint256,uint256)", [
      BigInt(escrowId),
      BigInt(index),
    ]);
    return sendTx(config.public.escrowContract as string, data);
  };

  const resolveDispute = async (
    escrowId: number,
    index: number,
    releaseToFreelancer: boolean
  ) => {
    const data = encodeCall("function resolveDispute(uint256,uint256,bool)", [
      BigInt(escrowId),
      BigInt(index),
      releaseToFreelancer,
    ]);
    return sendTx(config.public.escrowContract as string, data);
  };

  return {
    createEscrow,
    approveToken,
    fundEscrow,
    submitMilestone,
    approveMilestone,
    releasePayment,
    openDispute,
    resolveDispute,
  };
};
