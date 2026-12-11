<template>
  <v-app>
    <v-app-bar
      flat
      class="px-2"
      color="transparent"
      style="backdrop-filter: blur(8px)"
    >
      <v-container class="d-flex align-center">
        <NuxtLink to="/" class="d-flex align-center ga-2">
          <v-avatar color="primary" size="36">
            <v-icon icon="mdi-shield-lock" color="white" size="20" />
          </v-avatar>
          <span class="font-display text-h6 font-weight-bold">ChainEscrow</span>
        </NuxtLink>
        <v-spacer />
        <template v-if="!auth.isAuthenticated">
          <v-btn variant="text" to="/login">Sign in</v-btn>
          <v-btn color="primary" to="/register" class="ml-2">Get started</v-btn>
        </template>
        <template v-else>
          <v-btn variant="text" to="/projects">Projects</v-btn>
          <v-chip
            class="mr-3"
            color="primary"
            variant="tonal"
            prepend-icon="mdi-account"
          >
            {{ auth.user?.full_name }}
          </v-chip>
          <!-- in layouts/default.vue, next to the user chip -->
          <v-menu v-if="auth.isAuthenticated" offset-y>
            <template #activator="{ props }">
              <v-btn v-bind="props" icon variant="text">
                <v-badge :content="notif.notifications.length" color="error">
                  <v-icon>mdi-bell-outline</v-icon>
                </v-badge>
              </v-btn>
            </template>
            <v-list
              density="compact"
              style="min-width: 320px; max-height: 400px; overflow-y: auto"
            >
              <v-list-item v-if="notif.notifications.length === 0">
                <v-list-item-title class="text-medium-emphasis"
                  >No notifications</v-list-item-title
                >
              </v-list-item>
              <v-list-item v-for="n in notif.notifications" :key="n.id">
                <v-list-item-title class="font-weight-medium">{{
                  n.title
                }}</v-list-item-title>
                <v-list-item-subtitle>{{ n.message }}</v-list-item-subtitle>
              </v-list-item>
            </v-list>
          </v-menu>
          <v-btn variant="text" to="/dashboard">Dashboard</v-btn>
          <v-btn variant="tonal" color="error" @click="logout">Sign out</v-btn>
        </template>
      </v-container>
    </v-app-bar>

    <v-main>
      <slot />
    </v-main>

    <v-footer class="text-center d-block py-6" color="transparent">
      <div class="text-body-2 text-medium-emphasis">
        © {{ new Date().getFullYear() }} ChainEscrow · Built on Base Sepolia
      </div>
    </v-footer>
  </v-app>
</template>

<script setup lang="ts">
import { onMounted, onUnmounted } from "vue";
const auth = useAuthStore();
const router = useRouter();

const notif = useNotifications();
onMounted(() => notif.connect());
onUnmounted(() => notif.disconnect());
const logout = () => {
  auth.logout();
  router.push("/");
};
</script>
