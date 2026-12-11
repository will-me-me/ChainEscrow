export const useNotifications = () => {
  const auth = useAuthStore();
  const { request } = useApi();
  const notifications = ref<any[]>([]);
  const connected = ref(false);
  let ws: WebSocket | null = null;

  const hydrate = async () => {
    if (!auth.accessToken) return;
    try {
      notifications.value = await request<any[]>("/notifications?limit=20");
    } catch {}
  };

  const markRead = async (id: string) => {
    try {
      await request(`/notifications/${id}/read`, { method: "PATCH" });
      const n = notifications.value.find((x) => x.id === id);
      if (n) n.is_read = true;
    } catch {}
  };

  const connect = () => {
    if (!auth.accessToken) return;
    const config = useRuntimeConfig();
    const base = config.public.apiBase.replace("/api/v1", "");
    const wsUrl =
      base.replace("http", "ws") +
      `/ws/notifications?token=${auth.accessToken}`;
    ws = new WebSocket(wsUrl);
    ws.onopen = () => {
      connected.value = true;
    };
    ws.onclose = () => {
      connected.value = false;
    };
    ws.onmessage = (event) => {
      const data = JSON.parse(event.data);
      notifications.value.unshift(data);
    };
  };

  const unreadCount = computed(
    () => notifications.value.filter((n) => !n.is_read).length
  );

  const disconnect = () => {
    ws?.close();
    ws = null;
    connected.value = false;
  };

  return {
    notifications,
    connected,
    unreadCount,
    hydrate,
    markRead,
    connect,
    disconnect,
  };
};
