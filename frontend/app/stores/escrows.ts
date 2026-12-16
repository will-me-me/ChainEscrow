import { defineStore } from "pinia";

export interface Milestone {
  id: string;
  escrow_id: string;
  onchain_index: number;
  title: string;
  description: string;
  amount: string;
  status: "pending" | "submitted" | "approved" | "released" | "disputed";
  submitted_at: string | null;
  approved_at: string | null;
}

export interface Escrow {
  id: string;
  project_id: string;
  client_id: string;
  freelancer_id: string;
  contract_address: string;
  chain_id: number;
  onchain_escrow_id: number;
  total_amount: string;
  token_address: string;
  status: string;
  created_at: string;
}

export const useEscrowsStore = defineStore("escrows", {
  state: () => ({
    current: null as Escrow | null,
    milestones: [] as Milestone[],
    loading: false,
  }),
  actions: {
    async createFromProposal(
      proposalId: string,
      payload?: {
        milestones?: { title: string; description: string; amount: string }[];
      }
    ): Promise<Escrow> {
      const { request } = useApi();
      return await request<Escrow>("/escrows", {
        method: "POST",
        body: { proposal_id: proposalId, milestones: payload?.milestones },
      });
    },
    async load(escrowId: string) {
      const { request } = useApi();
      this.loading = true;
      try {
        this.current = await request<Escrow>(`/escrows/${escrowId}`);
        this.milestones = await request<Milestone[]>(
          `/escrows/${escrowId}/milestones`
        );
      } finally {
        this.loading = false;
      }
    },
    async confirmFunding(escrowId: string, txHash: string) {
      const { request } = useApi();
      this.current = await request<Escrow>(
        `/escrows/${escrowId}/confirm-funding`,
        {
          method: "POST",
          body: { tx_hash: txHash },
        }
      );
    },
    async submitMilestone(milestoneId: string) {
      const { request } = useApi();
      await request(`/milestones/${milestoneId}/submit`, { method: "POST" });
      await this.refreshMilestones();
    },
    async approveMilestone(milestoneId: string) {
      const { request } = useApi();
      await request(`/milestones/${milestoneId}/approve`, { method: "POST" });
      await this.refreshMilestones();
    },
    async confirmRelease(milestoneId: string, txHash: string) {
      const { request } = useApi();
      await request(`/milestones/${milestoneId}/confirm-release`, {
        method: "POST",
        body: { tx_hash: txHash },
      });
      await this.refreshMilestones();
    },
    async refreshMilestones() {
      if (!this.current) return;
      const { request } = useApi();
      this.milestones = await request<Milestone[]>(
        `/escrows/${this.current.id}/milestones`
      );
    },
  },
});
