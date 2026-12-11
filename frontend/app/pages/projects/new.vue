<template>
  <v-container class="py-10" style="max-width: 720px">
    <v-btn
      variant="text"
      to="/projects"
      prepend-icon="mdi-arrow-left"
      class="mb-4"
    >
      Back to projects
    </v-btn>
    <v-card class="pa-8" elevation="0" rounded="xl" border>
      <h1 class="font-display text-h5 font-weight-bold mb-1">
        Post a new project
      </h1>
      <p class="text-body-2 text-medium-emphasis mb-6">
        Describe the work clearly — freelancers will use this to draft
        proposals.
      </p>

      <v-form @submit.prevent="submit">
        <v-text-field v-model="title" label="Project title" required />
        <v-textarea
          v-model="description"
          label="Description"
          rows="5"
          required
          class="mt-2"
        />
        <v-text-field
          v-model="skillsText"
          label="Skills (comma-separated)"
          placeholder="Nuxt, FastAPI, Solidity"
          class="mt-2"
        />
        <v-row class="mt-2">
          <v-col cols="8">
            <v-text-field
              v-model="budgetAmount"
              label="Budget amount"
              type="number"
              required
            />
          </v-col>
          <v-col cols="4">
            <v-select v-model="budgetToken" :items="['USDC']" label="Token" />
          </v-col>
        </v-row>
        <v-text-field
          v-model="deadline"
          label="Deadline"
          type="date"
          required
          class="mt-2"
        />

        <v-alert v-if="error" type="error" variant="tonal" class="mt-4">{{
          error
        }}</v-alert>

        <v-btn
          type="submit"
          color="primary"
          block
          size="large"
          class="mt-6"
          :loading="loading"
        >
          Publish project
        </v-btn>
      </v-form>
    </v-card>
  </v-container>
</template>

<script setup lang="ts">
import { ref } from "vue";

definePageMeta({ middleware: "auth" });
const router = useRouter();
const projects = useProjectsStore();

const title = ref("");
const description = ref("");
const skillsText = ref("");
const budgetAmount = ref("");
const budgetToken = ref("USDC");
const deadline = ref("");
const loading = ref(false);
const error = ref("");

const submit = async () => {
  error.value = "";
  loading.value = true;
  try {
    const project = await projects.create({
      title: title.value,
      description: description.value,
      skills: skillsText.value
        .split(",")
        .map((s) => s.trim())
        .filter(Boolean),
      budget_amount: budgetAmount.value,
      budget_token: budgetToken.value,
      deadline: new Date(deadline.value).toISOString(),
    });
    router.push(`/projects/${project.id}`);
  } catch (e: any) {
    error.value = e?.data?.detail || "Failed to create project";
  } finally {
    loading.value = false;
  }
};
</script>
