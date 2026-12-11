<template>
  <v-container class="py-10" style="max-width: 840px">
    <v-skeleton-loader v-if="disputes.loading" type="article" />

    <template v-else-if="dispute">
      <v-btn
        variant="text"
        :to="`/escrows/${dispute.escrow_id}`"
        prepend-icon="mdi-arrow-left"
        class="mb-4"
      >
        Back to escrow
      </v-btn>

      <v-card class="pa-8 mb-6" elevation="0" rounded="xl" border>
        <div class="d-flex align-center mb-3">
          <v-icon icon="mdi-gavel" color="warning" size="28" class="mr-3" />
          <div>
            <h1 class="font-display text-h5 font-weight-bold">Dispute</h1>
            <div class="text-body-2 text-medium-emphasis">
              {{ dispute.reason }}
            </div>
          </div>
          <v-spacer />
          <v-chip
            :color="dispute.status === 'resolved' ? 'success' : 'warning'"
            variant="tonal"
          >
            {{ dispute.status }}
          </v-chip>
        </div>

        <v-divider class="my-4" />
        <p class="text-body-1 mb-4" style="white-space: pre-line">
          {{ dispute.description }}
        </p>

        <div class="text-caption text-medium-emphasis mb-2">Evidence</div>
        <div
          v-if="dispute.evidence.length === 0"
          class="text-body-2 text-medium-emphasis mb-4"
        >
          No evidence submitted yet.
        </div>
        <v-list v-else density="compact" class="bg-transparent mb-4">
          <v-list-item
            v-for="(url, i) in dispute.evidence"
            :key="i"
            :href="url"
            target="_blank"
          >
            <template #prepend
              ><v-icon icon="mdi-link-variant" size="18"
            /></template>
            <v-list-item-title
              class="text-body-2"
              style="word-break: break-all"
              >{{ url }}</v-list-item-title
            >
          </v-list-item>
        </v-list>

        <v-form
          v-if="dispute.status === 'open' && canSubmitEvidence"
          @submit.prevent="submitEvidence"
        >
          <v-text-field
            v-model="newEvidence"
            label="Add evidence URL (IPFS, Drive, etc.)"
            prepend-inner-icon="mdi-link-plus"
          />
          <v-btn
            type="submit"
            size="small"
            color="primary"
            variant="tonal"
            :loading="addingEvidence"
          >
            Add evidence
          </v-btn>
        </v-form>
      </v-card>

      <!-- Resolution panel -->
      <v-card
        v-if="dispute.status === 'resolved'"
        class="pa-8"
        elevation="0"
        rounded="xl"
        border
      >
        <div class="font-display text-h6 font-weight-bold mb-2">Resolution</div>
        <div class="text-body-1">
          {{
            dispute.resolution === "release_to_freelancer"
              ? "Funds were released to the freelancer."
              : "Funds were refunded to the client."
          }}
        </div>
        <div
          v-if="dispute.resolution_tx_hash"
          class="text-caption text-medium-emphasis mt-2 font-mono"
          style="word-break: break-all"
        >
          tx: {{ dispute.resolution_tx_hash }}
        </div>
      </v-card>

      <!-- Arbitrator resolve panel -->
      <v-card
        v-else-if="isArbitrator"
        class="pa-8"
        elevation="0"
        rounded="xl"
        border
      >
        <div class="font-display text-h6 font-weight-bold mb-4">
          Resolve dispute
        </div>
        <p class="text-body-2 text-medium-emphasis mb-4">
          This calls <code>resolveDispute</code> on-chain. Once executed, the
          funds move immediately.
        </p>
        <div class="d-flex ga-2 flex-wrap">
          <v-btn
            color="success"
            :loading="resolving === 'release'"
            @click="resolve('release_to_freelancer')"
          >
            Release to freelancer
          </v-btn>
          <v-btn
            color="error"
            :loading="resolving === 'refund'"
            @click="resolve('refund_to_client')"
          >
            Refund to client
          </v-btn>
        </div>
        <v-alert
          v-if="resolveError"
          type="error"
          variant="tonal"
          class="mt-4"
          >{{ resolveError }}</v-alert
        >
      </v-card>
    </template>
  </v-container>
</template>

<script setup lang="ts">
definePageMeta({ middleware: "auth" });

const route = useRoute();
const auth = useAuthStore();
const disputes = useDisputesStore();
const escrows = useEscrowsStore();
const contract = useContract();

const dispute = computed(() => disputes.current);
const newEvidence = ref("");
const addingEvidence = ref(false);
const resolving = ref<"" | "release" | "refund">("");
const resolveError = ref("");

const isArbitrator = computed(
  () => auth.user?.role === "arbitrator" || auth.user?.role === "admin"
);
const canSubmitEvidence = computed(() => !!auth.user);

onMounted(async () => {
  await disputes.load(String(route.params.id));
  if (dispute.value) {
    // Ensure escrow is loaded for the on-chain ids needed for resolve()
    await escrows.load(dispute.value.escrow_id);
  }
});

const submitEvidence = async () => {
  if (!newEvidence.value) return;
  addingEvidence.value = true;
  try {
    await disputes.addEvidence(dispute.value!.id, newEvidence.value);
    newEvidence.value = "";
  } finally {
    addingEvidence.value = false;
  }
};

const resolve = async (
  resolution: "release_to_freelancer" | "refund_to_client"
) => {
  resolveError.value = "";
  resolving.value =
    resolution === "release_to_freelancer" ? "release" : "refund";
  try {
    const escrow = escrows.current!;
    // Find the milestone's onchain_index from the milestone list
    const milestone = escrows.milestones.find(
      (m: any) => m.id === dispute.value!.milestone_id
    );
    if (!milestone) throw new Error("Milestone not found in escrow");

    const txHash = await contract.resolveDispute(
      escrow.onchain_escrow_id,
      milestone.onchain_index,
      resolution === "release_to_freelancer"
    );
    await waitForTx(txHash);

    await disputes.resolve(dispute.value!.id, {
      resolution,
      tx_hash: txHash,
    });
    await escrows.load(escrow.id);
  } catch (e: any) {
    resolveError.value = e?.message || e?.data?.detail || "Resolution failed";
  } finally {
    resolving.value = "";
  }
};

const waitForTx = async (hash: string) => {
  const eth = (window as any).ethereum;
  for (let i = 0; i < 120; i++) {
    const r = await eth.request({
      method: "eth_getTransactionReceipt",
      params: [hash],
    });
    if (r) {
      if (r.status !== "0x1") throw new Error("Transaction reverted");
      return r;
    }
    await new Promise((r) => setTimeout(r, 2000));
  }
  throw new Error("Timed out");
};
</script>
