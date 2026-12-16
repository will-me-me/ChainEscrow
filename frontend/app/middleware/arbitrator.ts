export default defineNuxtRouteMiddleware(() => {
  const auth = useAuthStore();
  auth.hydrate();
  if (!auth.accessToken) return navigateTo("/login");
  if (auth.user?.role !== "arbitrator" && auth.user?.role !== "admin") {
    return navigateTo("/dashboard");
  }
});
