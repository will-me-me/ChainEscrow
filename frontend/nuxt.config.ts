export default defineNuxtConfig({
  compatibilityDate: "2024-11-01",
  devtools: { enabled: true },
  modules: ["@pinia/nuxt", "vuetify-nuxt-module"],
  css: ["@mdi/font/css/materialdesignicons.css", "~/assets/css/main.css"],
  vuetify: {
    moduleOptions: {
      styles: { configFile: "assets/vuetify-settings.scss" },
    },
    vuetifyOptions: {
      theme: {
        defaultTheme: "chainescrow",
        themes: {
          chainescrow: {
            dark: false,
            colors: {
              primary: "#4F46E5",
              secondary: "#0EA5E9",
              accent: "#22D3EE",
              success: "#16A34A",
              warning: "#F59E0B",
              error: "#DC2626",
              background: "#F8FAFC",
              surface: "#FFFFFF",
            },
          },
        },
      },
      defaults: {
        VBtn: {
          style: "text-transform: none; letter-spacing: 0; font-weight: 600;",
        },
        VCard: { rounded: "xl" },
      },
    },
  },
  runtimeConfig: {
    public: {
      apiBase:
        process.env.NUXT_PUBLIC_API_BASE || "http://localhost:8000/api/v1",
      chainId: Number(process.env.NUXT_PUBLIC_CHAIN_ID || 84532),
      escrowContract: process.env.NUXT_PUBLIC_ESCROW_CONTRACT || "",
      mockUsdc: process.env.NUXT_PUBLIC_MOCK_USDC || "",
    },
  },
  app: {
    head: {
      title: "ChainEscrow — Decentralized Freelance Escrow",
      meta: [
        {
          name: "description",
          content:
            "Trustless escrow for freelance work, powered by Base Sepolia.",
        },
      ],
      link: [
        { rel: "preconnect", href: "https://fonts.googleapis.com" },
        {
          rel: "preconnect",
          href: "https://fonts.gstatic.com",
          crossorigin: "",
        },
        {
          rel: "stylesheet",
          href: "https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&family=Space+Grotesk:wght@500;600;700&display=swap",
        },
      ],
    },
  },
});
