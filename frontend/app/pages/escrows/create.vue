<template>
  <v-container class="py-10" style="max-width: 640px">
    <v-card class="pa-8" elevation="0" rounded="xl" border>
      <h1 class="font-display text-h5 font-weight-bold mb-1">Create escrow</h1>
      <p class="text-body-2 text-medium-emphasis mb-6">
        This will create the escrow on-chain and lock the funds in the contract.
      </p>

      <v-alert
        v-if="!wallet.linked"
        type="warning"
        variant="tonal"
        class="mb-4"
      >
        Connect your wallet before continuing.
        <v-btn
          size="small"
          color="warning"
          variant="flat"
          class="ml-3"
          @click="wallet.linkToAccount"
        >
          Connect
        </v-btn>
      </v-alert>

      <v-timeline density="compact" side="end" class="mb-4">
        <v-timeline-item
          v-for="(step, i) in steps"
          :key="i"
          :dot-color="step.done ? 'success' : step.active ? 'primary' : 'grey'"
          size="small"
        >
          <div class="font-weight-medium">{{ step.label }}</div>
          <div class="text-caption text-medium-emphasis">{{ step.hint }}</div>
        </v-timeline-item>
      </v-timeline>

      <v-alert v-if="error" type="error" variant="tonal" class="mb-4">{{
        error
      }}</v-alert>

      <v-btn
        color="primary"
        block
        size="large"
        :disabled="!wallet.linked || running"
        :loading="running"
        @click="run"
      >
        {{ running ? "Processing…" : "Create and fund escrow" }}
      </v-btn>
    </v-card>
  </v-container>
</template>

<script setup lang="ts">
import { ref, reactive, computed } from "vue";
definePageMeta({ middleware: "auth" });
const route = useRoute();
const router = useRouter();
const wallet = useWalletStore();
const escrows = useEscrowsStore();
const contract = useContract();
const config = useRuntimeConfig();

const proposalId = String(route.query.proposal || "");
const running = ref(false);
const error = ref("");

const stepState = reactive({
  metadata: false,
  approval: false,
  create: false,
  fund: false,
  confirm: false,
});

const steps = computed(() => [
  {
    label: "Create escrow record",
    hint: "Stored in MongoDB",
    done: stepState.metadata,
    active: !stepState.metadata,
  },
  {
    label: "Approve USDC spend",
    hint: "MetaMask will ask for allowance",
    done: stepState.approval,
    active: stepState.metadata && !stepState.approval,
  },
  {
    label: "Create on-chain escrow",
    hint: "Calls createEscrow()",
    done: stepState.create,
    active: stepState.approval && !stepState.create,
  },
  {
    label: "Fund the escrow",
    hint: "Calls fundEscrow()",
    done: stepState.fund,
    active: stepState.create && !stepState.fund,
  },
  {
    label: "Confirm funding",
    hint: "Backend verifies the receipt",
    done: stepState.confirm,
    active: stepState.fund && !stepState.confirm,
  },
]);

const run = async () => {
  error.value = "";
  running.value = true;
  try {
    // 1. Metadata
    const escrow = await escrows.createFromProposal(proposalId);
    stepState.metadata = true;

    // For the MVP we create a single-milestone escrow equal to the total.
    // A richer milestone editor can replace this later.
    const total = escrow.total_amount;
    const milestoneAmounts = [total];

    // 2. Approve token
    const approvalTx = await contract.approveToken(
      config.public.mockUsdc as string,
      config.public.escrowContract as string,
      total
    );
    await waitForTx(approvalTx);
    stepState.approval = true;

    // 3. Create escrow on-chain — note: we must know the freelancer's wallet
    const details = await fetchEscrowParties(escrow);
    const createTx = await contract.createEscrow({
      freelancerAddress: details.freelancerWallet,
      arbitratorAddress: details.arbitratorWallet, // backend should return this
      tokenAddress: config.public.mockUsdc as string,
      totalBaseUnits: total,
      milestoneAmountsBaseUnits: milestoneAmounts,
    });
    await waitForTx(createTx);
    stepState.create = true;

    // 4. Fund
    const fundTx = await contract.fundEscrow(
      escrow.onchain_escrow_id ?? 0,
      total
    );
    await waitForTx(fundTx);
    stepState.fund = true;

    // 5. Confirm
    await escrows.confirmFunding(escrow.id, fundTx);
    stepState.confirm = true;

    router.push(`/escrows/${escrow.id}`);
  } catch (e: any) {
    error.value = e?.message || e?.data?.detail || "Something went wrong";
  } finally {
    running.value = false;
  }
};

const waitForTx = async (hash: string) => {
  // Poll via MetaMask provider until receipt is mined
  const eth = (window as any).ethereum;
  for (let i = 0; i < 120; i++) {
    const receipt = await eth.request({
      method: "eth_getTransactionReceipt",
      params: [hash],
    });
    if (receipt) {
      if (receipt.status !== "0x1") throw new Error("Transaction reverted");
      return receipt;
    }
    await new Promise((r) => setTimeout(r, 2000));
  }
  throw new Error("Timed out waiting for confirmation");
};

const fetchEscrowParties = async (_escrow: any) => {
  // Backend must expose the freelancer + arbitrator wallet addresses.
  // Minimal version: call /users/{id} is public, but wallets are not.
  // For MVP, assume your backend can return them in the escrow detail
  // after you add `freelancer_wallet` and `arbitrator_wallet` to EscrowOut.
  const { request } = useApi();
  const parties = await request<{
    freelancer_wallet: string;
    arbitrator_wallet: string;
  }>(`/escrows/${_escrow.id}/parties`);
  return parties;
};
</script>
