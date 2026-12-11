export const useNotifications = () => {
  const auth = useAuthStore();
  const notifications = ref<any[]>([]);
  const connected = ref(false);
  let ws: WebSocket | null = null;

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
      // Optional: trigger a toast
    };
  };

  const disconnect = () => {
    ws?.close();
    ws = null;
    connected.value = false;
  };

  return { notifications, connected, connect, disconnect };
};
