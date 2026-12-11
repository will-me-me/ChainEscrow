<template>
  <v-dialog v-model="model" max-width="540" persistent>
    <v-card class="pa-6">
      <h2 class="font-display text-h6 font-weight-bold mb-1">Open a dispute</h2>
      <p class="text-body-2 text-medium-emphasis mb-4">
        This will freeze the milestone on-chain. Only the arbitrator can release
        or refund the funds afterward.
      </p>

      <v-form @submit.prevent="submit">
        <v-text-field v-model="reason" label="Short reason" required />
        <v-textarea
          v-model="description"
          label="What happened?"
          rows="4"
          required
          class="mt-2"
        />
        <v-alert v-if="error" type="error" variant="tonal" class="mt-3">{{
          error
        }}</v-alert>
        <div class="d-flex ga-2 justify-end mt-4">
          <v-btn variant="text" :disabled="busy" @click="model = false"
            >Cancel</v-btn
          >
          <v-btn type="submit" color="warning" :loading="busy">
            Sign & open dispute
          </v-btn>
        </div>
      </v-form>
    </v-card>
  </v-dialog>
</template>

<script setup lang="ts">
const model = defineModel<boolean>({ required: true });
const props = defineProps<{
  escrowId: string;
  onchainEscrowId: number;
  milestoneId: string;
  milestoneIndex: number;
}>();
const emit = defineEmits<{ opened: [disputeId: string] }>();

const contract = useContract();
const disputes = useDisputesStore();

const reason = ref("");
const description = ref("");
const busy = ref(false);
const error = ref("");

const submit = async () => {
  busy.value = true;
  error.value = "";
  try {
    // 1. On-chain: openDispute
    const txHash = await contract.openDispute(
      props.onchainEscrowId,
      props.milestoneIndex
    );
    await waitForTx(txHash);
    // 2. Backend: register
    const d = await disputes.open({
      escrow_id: props.escrowId,
      milestone_id: props.milestoneId,
      reason: reason.value,
      description: description.value,
      tx_hash: txHash,
    });
    emit("opened", d.id);
    model.value = false;
  } catch (e: any) {
    error.value = e?.message || e?.data?.detail || "Failed to open dispute";
  } finally {
    busy.value = false;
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
