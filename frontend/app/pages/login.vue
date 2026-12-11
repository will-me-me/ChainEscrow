<template>
  <v-container class="py-16" style="max-width: 480px">
    <v-card class="pa-8" elevation="0" rounded="xl" border>
      <div class="font-display text-h5 font-weight-bold mb-1">Welcome back</div>
      <div class="text-body-2 text-medium-emphasis mb-6">
        Sign in to your ChainEscrow account.
      </div>

      <v-form @submit.prevent="submit">
        <v-text-field
          v-model="email"
          label="Email"
          type="email"
          prepend-inner-icon="mdi-email-outline"
          required
        />
        <v-text-field
          v-model="password"
          label="Password"
          type="password"
          prepend-inner-icon="mdi-lock-outline"
          required
          class="mt-2"
        />

        <v-alert
          v-if="error"
          type="error"
          variant="tonal"
          density="compact"
          class="mt-2"
          >{{ error }}</v-alert
        >

        <v-btn
          type="submit"
          color="primary"
          block
          size="large"
          class="mt-6"
          :loading="loading"
        >
          Sign in
        </v-btn>
      </v-form>

      <div class="text-center text-body-2 mt-6">
        No account?
        <NuxtLink to="/register" class="text-primary font-weight-medium"
          >Create one</NuxtLink
        >
      </div>
    </v-card>
  </v-container>
</template>

<script setup lang="ts">
import { ref } from "vue";
import { useAuthStore } from "~/stores/auth";
const auth = useAuthStore();
const router = useRouter();

const email = ref("");
const password = ref("");
const loading = ref(false);
const error = ref("");

const submit = async () => {
  error.value = "";
  loading.value = true;
  try {
    await auth.login({ email: email.value, password: password.value });
    router.push("/dashboard");
  } catch (e: any) {
    error.value = e?.data?.detail || "Login failed";
  } finally {
    loading.value = false;
  }
};
</script>
