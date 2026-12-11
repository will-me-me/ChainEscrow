<template>
  <v-container class="py-10">
    <v-btn
      variant="text"
      to="/projects"
      prepend-icon="mdi-arrow-left"
      class="mb-4"
    >
      Back
    </v-btn>

    <v-skeleton-loader v-if="loading" type="article" />

    <template v-else-if="project">
      <v-row>
        <v-col cols="12" md="8">
          <v-card class="pa-8" elevation="0" rounded="xl" border>
            <div class="d-flex align-center mb-3">
              <v-chip color="primary" variant="tonal">{{
                project.budget.token
              }}</v-chip>
              <v-spacer />
              <v-chip size="small" variant="outlined">{{
                project.status
              }}</v-chip>
            </div>
            <h1 class="font-display text-h4 font-weight-bold mb-3">
              {{ project.title }}
            </h1>
            <p class="text-body-1 mb-4" style="white-space: pre-line">
              {{ project.description }}
            </p>

            <div class="d-flex flex-wrap ga-1 mb-4">
              <v-chip
                v-for="s in project.skills"
                :key="s"
                size="small"
                variant="outlined"
                >{{ s }}</v-chip
              >
            </div>

            <v-divider class="my-4" />
            <v-row>
              <v-col cols="6">
                <div class="text-caption text-medium-emphasis">Budget</div>
                <div class="font-display text-h6 font-weight-bold">
                  {{ project.budget.amount }} {{ project.budget.token }}
                </div>
              </v-col>
              <v-col cols="6">
                <div class="text-caption text-medium-emphasis">Deadline</div>
                <div class="font-display text-h6 font-weight-bold">
                  {{ new Date(project.deadline).toLocaleDateString() }}
                </div>
              </v-col>
            </v-row>
          </v-card>

          <!-- Proposals list (client view) -->
          <v-card
            v-if="auth.user?.id === project.client_id"
            class="pa-6 mt-6"
            elevation="0"
            rounded="xl"
            border
          >
            <h2 class="font-display text-h6 font-weight-bold mb-4">
              Proposals ({{ proposals.forProject.length }})
            </h2>
            <div
              v-if="proposals.forProject.length === 0"
              class="text-medium-emphasis"
            >
              No proposals yet.
            </div>
            <v-card
              v-for="p in proposals.forProject"
              :key="p.id"
              variant="outlined"
              class="pa-4 mb-3"
            >
              <div class="d-flex align-center mb-2">
                <div class="font-weight-medium">
                  {{ p.proposed_amount }} USDC · {{ p.estimated_days }} days
                </div>
                <v-spacer />
                <v-chip
                  size="small"
                  :color="statusColor(p.status)"
                  variant="tonal"
                >
                  {{ p.status }}
                </v-chip>
              </div>
              <p class="text-body-2 text-medium-emphasis mb-3">
                {{ p.cover_letter }}
              </p>
              <v-btn
                v-if="p.status === 'pending'"
                size="small"
                color="success"
                variant="tonal"
                :loading="acceptingId === p.id"
                @click="accept(p.id)"
              >
                Accept
              </v-btn>
            </v-card>
          </v-card>
        </v-col>

        <!-- Sidebar: submit proposal (freelancer view) -->
        <v-col cols="12" md="4">
          <v-card
            v-if="canSubmitProposal"
            class="pa-6"
            elevation="0"
            rounded="xl"
            border
          >
            <h2 class="font-display text-h6 font-weight-bold mb-3">
              Submit a proposal
            </h2>
            <v-form @submit.prevent="submitProposal">
              <v-textarea
                v-model="coverLetter"
                label="Cover letter"
                rows="5"
                required
              />
              <v-text-field
                v-model="proposedAmount"
                label="Your price (USDC)"
                type="number"
                required
                class="mt-2"
              />
              <v-text-field
                v-model="estimatedDays"
                label="Estimated days"
                type="number"
                required
                class="mt-2"
              />
              <v-alert
                v-if="proposalError"
                type="error"
                variant="tonal"
                class="mt-3"
              >
                {{ proposalError }}
              </v-alert>
              <v-btn
                type="submit"
                color="primary"
                block
                class="mt-4"
                :loading="submittingProposal"
              >
                Send proposal
              </v-btn>
            </v-form>
          </v-card>
        </v-col>
      </v-row>
    </template>
  </v-container>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from "vue";
definePageMeta({ middleware: "auth" });
const route = useRoute();
const router = useRouter();
const auth = useAuthStore();
const proposals = useProposalsStore();
const { request } = useApi();

const project = ref<any>(null);
const loading = ref(true);
const acceptingId = ref("");

const coverLetter = ref("");
const proposedAmount = ref("");
const estimatedDays = ref("");
const submittingProposal = ref(false);
const proposalError = ref("");

const isClient = computed(() => auth.user?.id === project.value?.client_id);
const canSubmitProposal = computed(
  () =>
    !!project.value &&
    !isClient.value &&
    project.value.status === "open" &&
    auth.user?.role === "freelancer"
);

const statusColor = (s: string) =>
  s === "accepted" ? "success" : s === "rejected" ? "error" : "primary";

const load = async () => {
  loading.value = true;
  try {
    project.value = await request(`/projects/${route.params.id}`);
    if (isClient.value) {
      await proposals.loadForProject(String(route.params.id));
    }
  } finally {
    loading.value = false;
  }
};

const submitProposal = async () => {
  proposalError.value = "";
  submittingProposal.value = true;
  try {
    await proposals.submit(String(route.params.id), {
      cover_letter: coverLetter.value,
      proposed_amount: proposedAmount.value,
      estimated_days: Number(estimatedDays.value),
    });
    coverLetter.value = "";
    proposedAmount.value = "";
    estimatedDays.value = "";
  } catch (e: any) {
    proposalError.value = e?.data?.detail || "Failed to submit";
  } finally {
    submittingProposal.value = false;
  }
};

const accept = async (proposalId: string) => {
  acceptingId.value = proposalId;
  try {
    await proposals.accept(proposalId);
    // Send the client straight to escrow creation
    router.push(`/escrows/create?proposal=${proposalId}`);
  } finally {
    acceptingId.value = "";
  }
};

onMounted(load);
</script>
