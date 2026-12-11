import { defineStore } from "pinia";

interface User {
  id: string;
  full_name: string;
  email: string;
  role: string;
}

interface TokenPair {
  access_token: string;
  refresh_token: string;
  token_type: string;
}

export const useAuthStore = defineStore("auth", {
  state: () => ({
    accessToken: "" as string,
    refreshToken: "" as string,
    user: null as User | null,
  }),
  getters: {
    isAuthenticated: (s) => !!s.accessToken && !!s.user,
  },
  actions: {
    persist() {
      if (import.meta.client) {
        localStorage.setItem("ce_at", this.accessToken);
        localStorage.setItem("ce_rt", this.refreshToken);
      }
    },
    hydrate() {
      if (import.meta.client) {
        this.accessToken = localStorage.getItem("ce_at") || "";
        this.refreshToken = localStorage.getItem("ce_rt") || "";
      }
    },
    async register(payload: {
      full_name: string;
      email: string;
      password: string;
      role: string;
    }) {
      const config = useRuntimeConfig();
      await $fetch(`${config.public.apiBase}/auth/register`, {
        method: "POST",
        body: payload,
      });
      await this.login({ email: payload.email, password: payload.password });
    },
    async login(payload: { email: string; password: string }) {
      const config = useRuntimeConfig();
      const tokens = await $fetch<TokenPair>(
        `${config.public.apiBase}/auth/login`,
        {
          method: "POST",
          body: payload,
        }
      );
      this.accessToken = tokens.access_token;
      this.refreshToken = tokens.refresh_token;
      this.persist();
      await this.fetchMe();
    },
    async fetchMe() {
      const { request } = useApi();
      this.user = await request<User>("/users/me");
    },
    async tryRefresh(): Promise<boolean> {
      try {
        const config = useRuntimeConfig();
        const tokens = await $fetch<TokenPair>(
          `${config.public.apiBase}/auth/refresh`,
          {
            method: "POST",
            body: { refresh_token: this.refreshToken },
          }
        );
        this.accessToken = tokens.access_token;
        this.refreshToken = tokens.refresh_token;
        this.persist();
        return true;
      } catch {
        this.logout();
        return false;
      }
    },
    logout() {
      this.accessToken = "";
      this.refreshToken = "";
      this.user = null;
      if (import.meta.client) {
        localStorage.removeItem("ce_at");
        localStorage.removeItem("ce_rt");
      }
    },
  },
});
