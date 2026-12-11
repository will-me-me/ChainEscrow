<template>
  <v-container class="py-10">
    <div class="d-flex align-center mb-6">
      <div>
        <h1 class="font-display text-h4 font-weight-bold">Open projects</h1>
        <p class="text-body-2 text-medium-emphasis">
          Browse work and submit a proposal.
        </p>
      </div>
      <v-spacer />
      <v-btn
        v-if="auth.user?.role === 'client'"
        color="primary"
        prepend-icon="mdi-plus"
        to="/projects/new"
      >
        New project
      </v-btn>
    </div>

    <v-alert v-if="store.error" type="error" variant="tonal" class="mb-4">
      {{ store.error }}
    </v-alert>

    <v-row v-if="store.loading">
      <v-col v-for="n in 3" :key="n" cols="12" md="4">
        <v-skeleton-loader type="card" />
      </v-col>
    </v-row>

    <v-row v-else-if="store.projects.length === 0">
      <v-col cols="12" class="text-center py-12">
        <v-icon
          icon="mdi-briefcase-off-outline"
          size="48"
          class="text-medium-emphasis mb-3"
        />
        <div class="text-h6 text-medium-emphasis">No open projects yet</div>
      </v-col>
    </v-row>

    <v-row v-else>
      <v-col v-for="p in store.projects" :key="p.id" cols="12" md="4">
        <v-card
          class="pa-5 h-100 d-flex flex-column"
          elevation="0"
          rounded="xl"
          border
        >
          <div class="d-flex align-center mb-2">
            <v-chip size="x-small" color="primary" variant="tonal">{{
              p.budget.token
            }}</v-chip>
            <v-spacer />
            <span class="text-caption text-medium-emphasis">
              {{ daysLeft(p.deadline) }}d left
            </span>
          </div>
          <div class="font-display text-h6 font-weight-bold mb-2">
            {{ p.title }}
          </div>
          <div class="text-body-2 text-medium-emphasis mb-3" style="flex: 1">
            {{ p.description.slice(0, 120) }}…
          </div>
          <div class="d-flex flex-wrap ga-1 mb-4">
            <v-chip
              v-for="s in p.skills.slice(0, 4)"
              :key="s"
              size="x-small"
              variant="outlined"
            >
              {{ s }}
            </v-chip>
          </div>
          <div class="d-flex align-center">
            <span class="font-display text-h6 font-weight-bold">
              {{ p.budget.amount }} {{ p.budget.token }}
            </span>
            <v-spacer />
            <v-btn
              size="small"
              color="primary"
              variant="tonal"
              :to="`/projects/${p.id}`"
            >
              View
            </v-btn>
          </div>
        </v-card>
      </v-col>
    </v-row>
  </v-container>
</template>

<script setup lang="ts">
import { onMounted } from "vue";
definePageMeta({ layout: "default" });
const store = useProjectsStore();
const auth = useAuthStore();

onMounted(() => store.fetchOpen());

const daysLeft = (iso: string) => {
  const diff = new Date(iso).getTime() - Date.now();
  return Math.max(0, Math.ceil(diff / 86400000));
};
</script>
