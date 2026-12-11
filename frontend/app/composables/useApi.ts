export const useApi = () => {
  const config = useRuntimeConfig();
  const auth = useAuthStore();

  const request = async <T>(path: string, opts: any = {}): Promise<T> => {
    const headers: Record<string, string> = { ...(opts.headers || {}) };
    if (auth.accessToken) headers.Authorization = `Bearer ${auth.accessToken}`;

    try {
      return await $fetch<T>(`${config.public.apiBase}${path}`, {
        ...opts,
        headers,
      });
    } catch (err: any) {
      if (err?.response?.status === 401 && auth.refreshToken) {
        const ok = await auth.tryRefresh();
        if (ok) {
          headers.Authorization = `Bearer ${auth.accessToken}`;
          return await $fetch<T>(`${config.public.apiBase}${path}`, {
            ...opts,
            headers,
          });
        }
      }
      throw err;
    }
  };

  return { request };
};
