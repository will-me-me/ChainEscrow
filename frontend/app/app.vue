<template>
  <NuxtLayout>
    <NuxtPage />
  </NuxtLayout>
</template>

<script setup lang="ts">
import { useAuthStore } from "~/stores/auth";
import { onMounted } from "vue";
const auth = useAuthStore();

onMounted(async () => {
  auth.hydrate();
  if (auth.accessToken && !auth.user) {
    try {
      await auth.fetchMe();
    } catch {
      auth.logout();
    }
  }
  if (auth.accessToken) {
    const notif = useNotifications();
    await notif.hydrate();
    notif.connect();
  }
});
onMounted(async () => {
  auth.hydrate();
  if (auth.accessToken && !auth.user) {
    try {
      await auth.fetchMe();
    } catch {
      auth.logout();
    }
  }
});
</script>
