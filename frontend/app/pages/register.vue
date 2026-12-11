<template>
  <v-container class="py-16" style="max-width: 520px">
    <v-card class="pa-8" elevation="0" rounded="xl" border>
      <div class="font-display text-h5 font-weight-bold mb-1">
        Create your account
      </div>
      <div class="text-body-2 text-medium-emphasis mb-6">
        Join as a client or a freelancer.
      </div>

      <v-form @submit.prevent="submit">
        <v-text-field
          v-model="fullName"
          label="Full name"
          prepend-inner-icon="mdi-account-outline"
          required
        />
        <v-text-field
          v-model="email"
          label="Email"
          type="email"
          prepend-inner-icon="mdi-email-outline"
          required
          class="mt-2"
        />
        <v-text-field
          v-model="password"
          label="Password"
          type="password"
          prepend-inner-icon="mdi-lock-outline"
          required
          class="mt-2"
        />

        <div class="text-caption text-medium-emphasis mt-4 mb-2">
          I'm joining as
        </div>
        <v-btn-toggle
          v-model="role"
          mandatory
          divided
          variant="outlined"
          class="w-100"
        >
          <v-btn value="client" class="flex-grow-1">Client</v-btn>
          <v-btn value="freelancer" class="flex-grow-1">Freelancer</v-btn>
        </v-btn-toggle>

        <v-alert
          v-if="error"
          type="error"
          variant="tonal"
          density="compact"
          class="mt-4"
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
          Create account
        </v-btn>
      </v-form>

      <div class="text-center text-body-2 mt-6">
        Already registered?
        <NuxtLink to="/login" class="text-primary font-weight-medium"
          >Sign in</NuxtLink
        >
      </div>
    </v-card>
  </v-container>
</template>

<script setup lang="ts">
const auth = useAuthStore();
const router = useRouter();

const fullName = ref("");
const email = ref("");
const password = ref("");
const role = ref<"client" | "freelancer">("client");
const loading = ref(false);
const error = ref("");

const submit = async () => {
  error.value = "";
  loading.value = true;
  try {
    await auth.register({
      full_name: fullName.value,
      email: email.value,
      password: password.value,
      role: role.value,
    });
    router.push("/dashboard");
  } catch (e: any) {
    error.value = e?.data?.detail || "Registration failed";
  } finally {
    loading.value = false;
  }
};
</script>
