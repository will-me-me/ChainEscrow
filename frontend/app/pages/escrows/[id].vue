<template>
  <v-container class="py-10">
    <v-skeleton-loader v-if="escrows.loading" type="article" />

    <template v-else-if="escrow">
      <div class="d-flex align-center mb-6">
        <div>
          <div class="text-body-2 text-medium-emphasis">
            Escrow #{{ escrow.onchain_escrow_id }}
          </div>
          <h1 class="font-display text-h4 font-weight-bold">Escrow details</h1>
        </div>
        <v-spacer />
        <v-chip
          :color="escrow.status === 'completed' ? 'success' : 'primary'"
          variant="tonal"
        >
          {{ escrow.status }}
        </v-chip>
      </div>

      <v-row>
        <v-col cols="12" md="4">
          <v-card class="pa-5" elevation="0" rounded="xl" border>
            <div class="text-caption text-medium-emphasis">Total</div>
            <div class="font-display text-h5 font-weight-bold">
              {{ formatUsdc(escrow.total_amount) }} USDC
            </div>
            <div class="text-caption text-medium-emphasis mt-2">Contract</div>
            <div class="text-body-2 font-mono" style="word-break: break-all">
              {{ escrow.contract_address }}
            </div>
          </v-card>
        </v-col>

        <v-col cols="12" md="8">
          <v-card class="pa-5" elevation="0" rounded="xl" border>
            <h2 class="font-display text-h6 font-weight-bold mb-4">
              Milestones
            </h2>

            <v-card
              v-for="m in escrows.milestones"
              :key="m.id"
              variant="outlined"
              class="pa-4 mb-3"
            >
              <div class="d-flex align-center mb-2">
                <div class="font-weight-medium">{{ m.title }}</div>
                <v-spacer />
                <v-chip
                  size="small"
                  :color="milestoneColor(m.status)"
                  variant="tonal"
                >
                  {{ m.status }}
                </v-chip>
              </div>
              <div class="text-body-2 text-medium-emphasis mb-2">
                {{ formatUsdc(m.amount) }} USDC
              </div>

              <div class="d-flex ga-2">
                <!-- Freelancer: submit -->
                <v-btn
                  v-if="isFreelancer && m.status === 'pending'"
                  size="small"
                  color="primary"
                  variant="tonal"
                  :loading="busy === m.id"
                  @click="doSubmit(m)"
                >
                  Submit milestone
                </v-btn>

                <!-- Client: approve -->
                <v-btn
                  v-if="isClient && m.status === 'submitted'"
                  size="small"
                  color="success"
                  variant="tonal"
                  :loading="busy === m.id"
                  @click="doApprove(m)"
                >
                  Approve
                </v-btn>

                <!-- Client: release -->
                <v-btn
                  v-if="isClient && m.status === 'approved'"
                  size="small"
                  color="primary"
                  :loading="busy === m.id"
                  @click="doRelease(m)"
                >
                  Release payment
                </v-btn>

                <!-- inside the milestone card's action row -->
                <v-btn
                  v-if="canDispute(m)"
                  size="small"
                  color="warning"
                  variant="tonal"
                  prepend-icon="mdi-gavel"
                  @click="openDialogFor(m)"
                >
                  Open dispute
                </v-btn>
              </div>
            </v-card>
          </v-card>
        </v-col>
      </v-row>
    </template>
    <OpenDisputeDialog
      v-if="disputeTarget"
      v-model="disputeDialogOpen"
      :escrow-id="escrow!.id"
      :onchain-escrow-id="escrow!.onchain_escrow_id"
      :milestone-id="disputeTarget.id"
      :milestone-index="disputeTarget.onchain_index"
      @opened="onDisputeOpened"
    />
  </v-container>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from "vue";
definePageMeta({ middleware: "auth" });
const route = useRoute();
const auth = useAuthStore();
const escrows = useEscrowsStore();
const contract = useContract();

const busy = ref("");
import OpenDisputeDialog from "~/components/OpenDisputeDialog.vue";

const disputeDialogOpen = ref(false);
const disputeTarget = ref<any>(null);

const canDispute = (m: any) =>
  (isClient.value || isFreelancer.value) &&
  (m.status === "submitted" || m.status === "approved");

const openDialogFor = (m: any) => {
  disputeTarget.value = m;
  disputeDialogOpen.value = true;
};

const onDisputeOpened = (id: string) => {
  router.push(`/disputes/${id}`);
};

const escrow = computed(() => escrows.current);
const isClient = computed(() => auth.user?.id === escrow.value?.client_id);
const isFreelancer = computed(
  () => auth.user?.id === escrow.value?.freelancer_id
);

const formatUsdc = (base: string) => (Number(base) / 1_000_000).toFixed(2);
const milestoneColor = (s: string) =>
  s === "released"
    ? "success"
    : s === "approved"
    ? "primary"
    : s === "submitted"
    ? "warning"
    : "grey";

const doSubmit = async (m: any) => {
  busy.value = m.id;
  try {
    // On-chain: submitMilestone
    const tx = await contract.submitMilestone(
      escrow.value!.onchain_escrow_id,
      m.onchain_index
    );
    await waitForTx(tx);
    // Backend mirror
    await escrows.submitMilestone(m.id);
  } finally {
    busy.value = "";
  }
};

const doApprove = async (m: any) => {
  busy.value = m.id;
  try {
    const tx = await contract.approveMilestone(
      escrow.value!.onchain_escrow_id,
      m.onchain_index
    );
    await waitForTx(tx);
    await escrows.approveMilestone(m.id);
  } finally {
    busy.value = "";
  }
};

const doRelease = async (m: any) => {
  busy.value = m.id;
  try {
    const tx = await contract.releasePayment(
      escrow.value!.onchain_escrow_id,
      m.onchain_index
    );
    await waitForTx(tx);
    await escrows.confirmRelease(m.id, tx);
  } finally {
    busy.value = "";
  }
};

const waitForTx = async (hash: string) => {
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
  throw new Error("Timed out");
};

onMounted(() => escrows.load(String(route.params.id)));
</script>
