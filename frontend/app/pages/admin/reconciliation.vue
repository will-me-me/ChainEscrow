<template>
  <v-container class="py-10">
    <div class="d-flex align-center mb-6">
      <div>
        <h1 class="font-display text-h4 font-weight-bold">Reconciliation</h1>
        <p class="text-body-2 text-medium-emphasis">
          Compare MongoDB against on-chain escrow state.
        </p>
      </div>
      <v-spacer />
      <v-btn
        color="primary"
        :loading="loading"
        @click="run"
        prepend-icon="mdi-refresh"
      >
        Run check
      </v-btn>
    </div>

    <v-row v-if="summary" class="mb-6">
      <v-col cols="4">
        <v-card class="pa-4" elevation="0" rounded="xl" border>
          <div class="text-caption text-medium-emphasis">Total</div>
          <div class="text-h4 font-display font-weight-bold">
            {{ summary.total }}
          </div>
        </v-card>
      </v-col>
      <v-col cols="4">
        <v-card class="pa-4" elevation="0" rounded="xl" border>
          <div class="text-caption text-medium-emphasis">In sync</div>
          <div class="text-h4 font-display font-weight-bold text-success">
            {{ summary.ok }}
          </div>
        </v-card>
      </v-col>
      <v-col cols="4">
        <v-card class="pa-4" elevation="0" rounded="xl" border>
          <div class="text-caption text-medium-emphasis">Drifted</div>
          <div
            class="text-h4 font-display font-weight-bold"
            :class="summary.drifted > 0 ? 'text-error' : 'text-success'"
          >
            {{ summary.drifted }}
          </div>
        </v-card>
      </v-col>
    </v-row>

    <v-card
      v-if="summary && summary.results.length"
      elevation="0"
      rounded="xl"
      border
    >
      <v-table>
        <thead>
          <tr>
            <th>Escrow</th>
            <th>On-chain ID</th>
            <th>Status</th>
            <th>Discrepancies</th>
            <th></th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="r in summary.results" :key="r.escrow_id">
            <td class="font-mono text-caption">
              {{ r.escrow_id ? r.escrow_id.slice(0, 8) + "…" : "—" }}
            </td>
            <td>{{ r.onchain_id }}</td>
            <td>
              <v-chip
                :color="r.ok ? 'success' : 'error'"
                size="small"
                variant="tonal"
              >
                {{ r.ok ? "synced" : "drifted" }}
              </v-chip>
            </td>
            <td>
              <div v-if="r.error" class="text-caption text-error">
                {{ r.error }}
              </div>
              <template v-else>
                <div
                  v-if="r.discrepancies.length === 0"
                  class="text-medium-emphasis"
                >
                  —
                </div>
                <div
                  v-for="(d, i) in r.discrepancies"
                  :key="i"
                  class="text-caption"
                >
                  <code>{{ d.field }}</code
                  >: db={{ d.db }} chain={{ d.chain }}
                </div>
              </template>
            </td>
            <td>
              <v-btn
                v-if="!r.ok"
                size="small"
                color="warning"
                variant="tonal"
                :loading="fixing === r.escrow_id"
                @click="fix(r.escrow_id)"
              >
                Fix
              </v-btn>
            </td>
          </tr>
        </tbody>
      </v-table>
    </v-card>

    <v-alert
      v-else-if="summary && summary.total === 0"
      type="info"
      variant="tonal"
      class="mt-4"
    >
      No non-terminal escrows to verify.
    </v-alert>
  </v-container>
</template>

<script setup lang="ts">
definePageMeta({ middleware: ["auth", "arbitrator"] });

const { request } = useApi();
const loading = ref(false);
const fixing = ref("");
const summary = ref<any>(null);

const run = async () => {
  loading.value = true;
  try {
    const data = await request("/admin/reconciliation");
    data.results = (data.results || []).map((r: any) => ({
      escrow_id: r.escrow_id ?? "",
      onchain_id: r.onchain_id ?? null,
      ok: !!r.ok,
      error: r.error ?? "",
      discrepancies: r.discrepancies ?? [],
    }));
    summary.value = data;
  } finally {
    loading.value = false;
  }
};

const fix = async (id: string) => {
  fixing.value = id;
  try {
    await request(`/admin/reconciliation/${id}/fix`, { method: "POST" });
    await run();
  } finally {
    fixing.value = "";
  }
};

onMounted(run);
</script>
