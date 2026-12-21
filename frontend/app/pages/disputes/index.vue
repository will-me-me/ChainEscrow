<template>
  <v-container class="py-10">
    <div class="d-flex align-center mb-6">
      <div>
        <h1 class="font-display text-h4 font-weight-bold">Disputes</h1>
        <p class="text-body-2 text-medium-emphasis">
          Review and resolve open disputes.
        </p>
      </div>
      <v-spacer />
      <v-chip color="primary" variant="tonal" prepend-icon="mdi-gavel">
        {{ disputes.length }} total
      </v-chip>
    </div>

    <v-alert v-if="error" type="error" variant="tonal" class="mb-4">{{
      error
    }}</v-alert>

    <v-row v-if="loading">
      <v-col v-for="n in 3" :key="n" cols="12" md="6">
        <v-skeleton-loader type="card" />
      </v-col>
    </v-row>

    <v-row v-else-if="disputes.length === 0">
      <v-col cols="12" class="text-center py-12">
        <v-icon icon="mdi-gavel" size="48" class="text-medium-emphasis mb-3" />
        <div class="text-h6 text-medium-emphasis">No disputes</div>
        <div class="text-body-2 text-medium-emphasis">All clear for now.</div>
      </v-col>
    </v-row>

    <v-row v-else>
      <v-col v-for="d in disputes" :key="d.id" cols="12" md="6">
        <v-card
          class="pa-5 h-100"
          elevation="0"
          rounded="xl"
          border
          :to="`/disputes/${d.id}`"
        >
          <div class="d-flex align-center mb-2">
            <v-chip
              size="small"
              :color="d.status === 'open' ? 'warning' : 'success'"
              variant="tonal"
            >
              {{ d.status }}
            </v-chip>
            <v-spacer />
            <span class="text-caption text-medium-emphasis">
              {{ new Date(d.created_at).toLocaleDateString() }}
            </span>
          </div>

          <div class="font-display text-h6 font-weight-bold mb-1">
            {{ d.reason }}
          </div>
          <p class="text-body-2 text-medium-emphasis mb-3">
            {{ d.description.slice(0, 160)
            }}{{ d.description.length > 160 ? "…" : "" }}
          </p>

          <div class="d-flex align-center ga-2">
            <v-chip v-if="d.evidence.length" size="x-small" variant="outlined">
              {{ d.evidence.length }} evidence
            </v-chip>
            <v-spacer />
            <v-btn
              v-if="canResolve"
              size="small"
              color="primary"
              variant="tonal"
              append-icon="mdi-arrow-right"
            >
              Review
            </v-btn>
          </div>
        </v-card>
      </v-col>
    </v-row>
  </v-container>
</template>

<script setup lang="ts">
definePageMeta({ middleware: "auth" });

const { request } = useApi();
const auth = useAuthStore();

const disputes = ref<any[]>([]);
const loading = ref(true);
const error = ref("");

const canResolve = computed(
  () => auth.user?.role === "arbitrator" || auth.user?.role === "admin"
);

const load = async () => {
  loading.value = true;
  error.value = "";
  try {
    disputes.value = await request<any[]>("/disputes");
  } catch (e: any) {
    error.value = e?.data?.detail || "Failed to load disputes";
  } finally {
    loading.value = false;
  }
};

onMounted(load);
</script>
