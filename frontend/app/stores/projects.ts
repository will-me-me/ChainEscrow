import { defineStore } from "pinia";

export interface Project {
  id: string;
  client_id: string;
  title: string;
  description: string;
  skills: string[];
  budget: { amount: string; token: string; token_address: string };
  deadline: string;
  status: string;
  created_at: string;
}

export const useProjectsStore = defineStore("projects", {
  state: () => ({
    projects: [] as Project[],
    loading: false,
    error: "" as string,
  }),
  actions: {
    async fetchOpen() {
      const { request } = useApi();
      this.loading = true;
      this.error = "";
      try {
        this.projects = await request<Project[]>("/projects?limit=50");
      } catch (e: any) {
        this.error = e?.data?.detail || "Failed to load projects";
      } finally {
        this.loading = false;
      }
    },

    async create(payload: {
      title: string;
      description: string;
      skills: string[];
      budget_amount: string;
      budget_token: string;
      deadline: string;
    }) {
      const { request } = useApi();
      const project = await request<Project>("/projects", {
        method: "POST",
        body: payload,
      });
      this.projects.unshift(project);
      return project;
    },
  },
});
