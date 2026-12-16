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

      <v-card class="pa-4 mb-4" variant="outlined" rounded="lg">
        <div class="d-flex align-center mb-3">
          <div class="font-weight-medium">Milestones</div>
          <v-spacer />
          <v-btn
            size="small"
            variant="tonal"
            color="primary"
            prepend-icon="mdi-plus"
            @click="addMilestone"
          >
            Add
          </v-btn>
        </div>

        <div
          v-for="(m, i) in milestones"
          :key="i"
          class="d-flex ga-2 align-center mb-2"
        >
          <v-text-field
            v-model="m.title"
            label="Title"
            density="compact"
            hide-details
          />
          <v-text-field
            v-model="m.amount"
            label="Amount (USDC)"
            type="number"
            density="compact"
            hide-details
            style="max-width: 140px"
          />
          <v-btn
            icon="mdi-delete-outline"
            size="small"
            variant="text"
            color="error"
            :disabled="milestones.length <= 1"
            @click="milestones.splice(i, 1)"
          />
        </div>

        <div class="text-caption text-medium-emphasis mt-2">
          Sum: {{ milestoneSum }} / {{ totalUsdc }} USDC
          <span v-if="milestoneSum !== totalUsdc" class="text-error ml-2">
            (must equal total)
          </span>
        </div>
      </v-card>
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

const milestones = ref([{ title: "Full delivery", amount: "" }]);
const totalUsdc = computed(() => {
  // From the escrow record's total_amount (base units -> USDC)
  return escrow.value
    ? (Number(escrow.value.total_amount) / 1_000_000).toFixed(2)
    : "0";
});
const milestoneSum = computed(() =>
  milestones.value.reduce((s, m) => s + (Number(m.amount) || 0), 0).toFixed(2)
);

const addMilestone = () => {
  milestones.value.push({ title: "", amount: "" });
};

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
    const escrow = await escrows.createFromProposal(proposalId, {
      milestones: milestones.value.map((m) => ({
        title: m.title,
        description: "",
        amount: String(Math.round(Number(m.amount) * 1_000_000)),
      })),
    });

    stepState.metadata = true;

    // 2. Approve token
    const approvalTx = await contract.approveToken(
      config.public.mockUsdc,
      config.public.escrowContract,
      escrow.total_amount
    );
    await waitForTx(approvalTx);
    stepState.approval = true;

    // 3. Create on-chain with milestone array
    const parties = await fetchEscrowParties(escrow);
    const msAmounts = milestones.value.map((m) =>
      String(Math.round(Number(m.amount) * 1_000_000))
    );
    const createTx = await contract.createEscrow({
      freelancerAddress: parties.freelancer_wallet,
      arbitratorAddress: parties.arbitrator_wallet,
      tokenAddress: config.public.mockUsdc,
      totalBaseUnits: escrow.total_amount,
      milestoneAmountsBaseUnits: msAmounts,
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
