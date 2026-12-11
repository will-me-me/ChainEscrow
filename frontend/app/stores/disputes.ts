import { defineStore } from "pinia";

export interface Dispute {
  id: string;
  escrow_id: string;
  milestone_id: string;
  initiated_by: string;
  reason: string;
  description: string;
  evidence: string[];
  status: "open" | "resolved" | "withdrawn";
  resolution: "release_to_freelancer" | "refund_to_client" | null;
  resolution_tx_hash: string | null;
  resolved_at: string | null;
  created_at: string;
}

export const useDisputesStore = defineStore("disputes", {
  state: () => ({
    current: null as Dispute | null,
    list: [] as Dispute[],
    loading: false,
  }),
  actions: {
    async open(payload: {
      escrow_id: string;
      milestone_id: string;
      reason: string;
      description: string;
      tx_hash: string;
    }) {
      const { request } = useApi();
      const d = await request<Dispute>("/disputes", {
        method: "POST",
        body: payload,
      });
      this.list.unshift(d);
      return d;
    },
    async load(id: string) {
      const { request } = useApi();
      this.loading = true;
      try {
        this.current = await request<Dispute>(`/disputes/${id}`);
      } finally {
        this.loading = false;
      }
    },
    async addEvidence(id: string, url: string) {
      const { request } = useApi();
      this.current = await request<Dispute>(`/disputes/${id}/evidence`, {
        method: "POST",
        body: { url },
      });
    },
    async resolve(
      id: string,
      payload: {
        resolution: "release_to_freelancer" | "refund_to_client";
        tx_hash: string;
        notes?: string;
      }
    ) {
      const { request } = useApi();
      this.current = await request<Dispute>(`/disputes/${id}/resolve`, {
        method: "POST",
        body: payload,
      });
    },
  },
});
