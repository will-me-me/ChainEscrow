import { defineStore } from "pinia";

export interface Proposal {
  id: string;
  project_id: string;
  freelancer_id: string;
  cover_letter: string;
  proposed_amount: string;
  estimated_days: number;
  status: "pending" | "accepted" | "rejected" | "withdrawn";
  created_at: string;
}

export const useProposalsStore = defineStore("proposals", {
  state: () => ({
    forProject: [] as Proposal[],
    mine: [] as Proposal[],
    loading: false,
  }),
  actions: {
    async loadForProject(projectId: string) {
      const { request } = useApi();
      this.loading = true;
      try {
        this.forProject = await request<Proposal[]>(
          `/projects/${projectId}/proposals`
        );
      } finally {
        this.loading = false;
      }
    },
    async loadMine() {
      const { request } = useApi();
      this.mine = await request<Proposal[]>("/projects/mine/proposals");
    },
    async submit(
      projectId: string,
      payload: {
        cover_letter: string;
        proposed_amount: string;
        estimated_days: number;
      }
    ) {
      const { request } = useApi();
      const p = await request<Proposal>(`/projects/${projectId}/proposals`, {
        method: "POST",
        body: payload,
      });
      this.mine.unshift(p);
      return p;
    },
    async accept(proposalId: string) {
      const { request } = useApi();
      return await request<Proposal>(`/proposals/${proposalId}/accept`, {
        method: "PATCH",
      });
    },
  },
});
