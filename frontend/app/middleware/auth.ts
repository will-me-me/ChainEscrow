export default defineNuxtRouteMiddleware(() => {
  const auth = useAuthStore();
  auth.hydrate();
  if (!auth.accessToken) return navigateTo("/login");
});
