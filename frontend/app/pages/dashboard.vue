<template>
  <v-container class="py-12">
    <!-- Header -->
    <div class="d-flex align-center mb-8">
      <div>
        <div class="text-body-2 text-medium-emphasis">Welcome back</div>
        <h1 class="font-display text-h4 font-weight-bold">
          {{ auth.user?.full_name }}
        </h1>
      </div>
      <v-spacer />
      <v-chip color="primary" variant="tonal" prepend-icon="mdi-shield-account">
        {{ auth.user?.role }}
      </v-chip>
    </div>

    <!-- Arbitrator / Admin dashboard -->
    <template v-if="isArbitrator">
      <v-row>
        <v-col cols="12" md="4">
          <v-card
            class="pa-6 h-100"
            elevation="0"
            rounded="xl"
            border
            to="/disputes"
          >
            <v-icon icon="mdi-gavel" color="warning" size="28" />
            <div class="font-display text-h6 font-weight-bold mt-3">
              Open disputes
            </div>
            <div class="text-h3 font-display font-weight-black mt-1">
              {{ openDisputeCount }}
            </div>
            <v-btn
              variant="text"
              color="warning"
              size="small"
              to="/disputes"
              class="mt-2 px-0"
              append-icon="mdi-arrow-right"
            >
              Review
            </v-btn>
          </v-card>
        </v-col>

        <v-col cols="12" md="4">
          <v-card
            class="pa-6 h-100"
            elevation="0"
            rounded="xl"
            border
            to="/admin/reconciliation"
          >
            <v-icon icon="mdi-scale-balance" color="primary" size="28" />
            <div class="font-display text-h6 font-weight-bold mt-3">
              Reconciliation
            </div>
            <div class="text-body-2 text-medium-emphasis mb-3">
              Verify MongoDB matches on-chain state.
            </div>
            <v-btn
              color="primary"
              size="small"
              variant="tonal"
              to="/admin/reconciliation"
              append-icon="mdi-arrow-right"
            >
              Run check
            </v-btn>
          </v-card>
        </v-col>

        <v-col cols="12" md="4">
          <v-card
            class="pa-6 h-100"
            elevation="0"
            rounded="xl"
            border
            to="/admin"
          >
            <v-icon
              icon="mdi-view-dashboard-outline"
              color="secondary"
              size="28"
            />
            <div class="font-display text-h6 font-weight-bold mt-3">
              Admin panel
            </div>
            <div class="text-body-2 text-medium-emphasis mb-3">
              Platform overview and operations.
            </div>
            <v-btn
              color="secondary"
              size="small"
              variant="tonal"
              to="/admin"
              append-icon="mdi-arrow-right"
            >
              Open
            </v-btn>
          </v-card>
        </v-col>
      </v-row>
    </template>

    <!-- Client / Freelancer dashboard -->
    <template v-else>
      <v-row>
        <v-col cols="12" md="4">
          <v-card class="pa-6 h-100" elevation="0" rounded="xl" border>
            <v-icon icon="mdi-briefcase-outline" color="primary" size="28" />
            <div class="font-display text-h6 font-weight-bold mt-3">
              Open projects
            </div>
            <div class="text-h3 font-display font-weight-black mt-1">
              {{ projects.projects.length }}
            </div>
            <v-btn
              variant="text"
              color="primary"
              size="small"
              to="/projects"
              class="mt-2 px-0"
              append-icon="mdi-arrow-right"
            >
              Browse all
            </v-btn>
          </v-card>
        </v-col>

        <v-col cols="12" md="4">
          <v-card class="pa-6 h-100" elevation="0" rounded="xl" border>
            <v-icon icon="mdi-wallet-outline" color="secondary" size="28" />
            <div class="font-display text-h6 font-weight-bold mt-3">Wallet</div>
            <div
              v-if="wallet.linked"
              class="text-body-2 text-medium-emphasis mt-1"
            >
              <v-chip color="success" size="small" variant="tonal"
                >Linked</v-chip
              >
              <div class="text-caption mt-2 font-mono">{{ shortAddr }}</div>
            </div>
            <template v-else>
              <div class="text-body-2 text-medium-emphasis mt-1 mb-3">
                Connect MetaMask to receive escrow payments.
              </div>
              <v-btn
                color="secondary"
                size="small"
                :loading="wallet.linking"
                @click="wallet.linkToAccount"
              >
                Connect wallet
              </v-btn>
            </template>
          </v-card>
        </v-col>

        <v-col cols="12" md="4">
          <v-card class="pa-6 h-100" elevation="0" rounded="xl" border>
            <v-icon icon="mdi-shield-lock-outline" color="success" size="28" />
            <div class="font-display text-h6 font-weight-bold mt-3">Escrow</div>
            <div class="text-body-2 text-medium-emphasis mb-3">
              Funds are locked in a smart contract until milestones are
              approved.
            </div>
            <v-btn
              color="success"
              size="small"
              variant="tonal"
              to="/projects"
              append-icon="mdi-arrow-right"
            >
              Go to projects
            </v-btn>
          </v-card>
        </v-col>
      </v-row>

      <!-- My projects / My proposals -->
      <v-row class="mt-6">
        <v-col cols="12" md="6">
          <v-card class="pa-6 h-100" elevation="0" rounded="xl" border>
            <div class="d-flex align-center mb-3">
              <h2 class="font-display text-h6 font-weight-bold">My projects</h2>
              <v-spacer />
              <v-btn
                v-if="auth.user?.role === 'client'"
                size="small"
                color="primary"
                variant="tonal"
                to="/projects/new"
                prepend-icon="mdi-plus"
              >
                New
              </v-btn>
            </div>

            <div
              v-if="myProjects.length === 0"
              class="text-body-2 text-medium-emphasis py-4"
            >
              No projects yet.
            </div>
            <v-list v-else density="compact" class="bg-transparent">
              <v-list-item
                v-for="p in myProjects"
                :key="p.id"
                :to="`/projects/${p.id}`"
                rounded="lg"
              >
                <template #prepend>
                  <v-icon icon="mdi-briefcase-outline" size="20" />
                </template>
                <v-list-item-title class="font-weight-medium">{{
                  p.title
                }}</v-list-item-title>
                <v-list-item-subtitle>
                  {{ p.budget.amount }} {{ p.budget.token }} · {{ p.status }}
                </v-list-item-subtitle>
              </v-list-item>
            </v-list>
          </v-card>
        </v-col>

        <v-col cols="12" md="6">
          <v-card class="pa-6 h-100" elevation="0" rounded="xl" border>
            <h2 class="font-display text-h6 font-weight-bold mb-3">
              My proposals
            </h2>

            <div
              v-if="myProposals.length === 0"
              class="text-body-2 text-medium-emphasis py-4"
            >
              No proposals yet.
            </div>
            <v-list v-else density="compact" class="bg-transparent">
              <v-list-item
                v-for="p in myProposals"
                :key="p.id"
                :to="`/projects/${p.project_id}`"
                rounded="lg"
              >
                <template #prepend>
                  <v-icon icon="mdi-file-document-outline" size="20" />
                </template>
                <v-list-item-title class="font-weight-medium">
                  {{ p.proposed_amount }} USDC · {{ p.estimated_days }} days
                </v-list-item-title>
                <v-list-item-subtitle>
                  <v-chip
                    size="x-small"
                    variant="tonal"
                    :color="proposalColor(p.status)"
                  >
                    {{ p.status }}
                  </v-chip>
                </v-list-item-subtitle>
              </v-list-item>
            </v-list>
          </v-card>
        </v-col>
      </v-row>
    </template>
  </v-container>
</template>

<script setup lang="ts">
definePageMeta({ middleware: "auth" });

const auth = useAuthStore();
const wallet = useWalletStore();
const projects = useProjectsStore();
const { request } = useApi();

const myProjects = ref<any[]>([]);
const myProposals = ref<any[]>([]);
const disputes = ref<any[]>([]);

const isArbitrator = computed(
  () => auth.user?.role === "arbitrator" || auth.user?.role === "admin"
);
const openDisputeCount = computed(
  () => disputes.value.filter((d) => d.status === "open").length
);

const shortAddr = computed(() =>
  wallet.address
    ? `${wallet.address.slice(0, 6)}…${wallet.address.slice(-4)}`
    : ""
);

const proposalColor = (s: string) =>
  s === "accepted" ? "success" : s === "rejected" ? "error" : "primary";

const loadMyData = async () => {
  if (isArbitrator.value) {
    try {
      disputes.value = await request<any[]>("/disputes");
    } catch {
      // ignore
    }
    return;
  }

  const results = await Promise.allSettled([
    request<any[]>("/projects/mine"),
    request<any[]>("/projects/mine/proposals"),
  ]);
  if (results[0].status === "fulfilled") myProjects.value = results[0].value;
  if (results[1].status === "fulfilled") myProposals.value = results[1].value;
};

onMounted(async () => {
  projects.fetchOpen();
  await loadMyData();
});
</script>
