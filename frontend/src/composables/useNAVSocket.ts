import { ref, onMounted, onUnmounted } from "vue";
import type { NAVRecord } from "@/types";

export function useNAVSocket() {
  const nav    = ref<NAVRecord | null>(null);
  const connected = ref(false);
  let ws: WebSocket | null = null;
  let pingInterval: ReturnType<typeof setInterval> | null = null;

  function connect() {
    const protocol = location.protocol === "https:" ? "wss" : "ws";
    ws = new WebSocket(`${protocol}://${location.host}/ws/nav`);

    ws.onopen = () => {
      connected.value = true;
      // Send periodic pings to keep connection alive
      pingInterval = setInterval(() => ws?.readyState === WebSocket.OPEN && ws.send("ping"), 30_000);
    };

    ws.onmessage = (event) => {
      try {
        const msg = JSON.parse(event.data);
        if (msg.type === "nav_update") {
          nav.value = msg.data as NAVRecord;
        }
      } catch { /* ignore malformed messages */ }
    };

    ws.onclose = () => {
      connected.value = false;
      if (pingInterval) clearInterval(pingInterval);
      // Reconnect after 3s
      setTimeout(connect, 3_000);
    };

    ws.onerror = () => ws?.close();
  }

  onMounted(connect);

  onUnmounted(() => {
    if (pingInterval) clearInterval(pingInterval);
    ws?.close();
  });

  return { nav, connected };
}
