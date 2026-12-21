import { defineStore } from "pinia";

export const useWalletStore = defineStore("wallet", {
  state: () => ({
    address: "" as string,
    linking: false,
    linked: false,
  }),
  actions: {
    async connect(): Promise<string> {
      const eth = (window as any).ethereum;
      if (!eth) throw new Error("MetaMask not detected");
      const accounts: string[] = await eth.request({
        method: "eth_requestAccounts",
      });
      this.address = accounts[0].toLowerCase();
      return this.address;
    },

    async linkToAccount() {
      if (!this.address) await this.connect();

      const accounts: string[] = await (window as any).ethereum.request({
        method: "eth_requestAccounts",
      });
      console.log("[linkToAccount] accounts:", accounts);
      this.address = accounts[0].toLowerCase();

      const { request } = useApi();
      const config = useRuntimeConfig();

      this.linking = true;
      try {
        const { nonce } = await request<{ nonce: string }>("/wallets/nonce", {
          method: "POST",
          body: { address: this.address },
        });

        const eth = (window as any).ethereum;
        const signature: string = await eth.request({
          method: "personal_sign",
          params: [nonce, this.address],
        });

        await request("/wallets/verify", {
          method: "POST",
          body: { address: this.address, signature },
        });

        this.linked = true;
      } finally {
        this.linking = false;
      }
    },
  },
});
