import { useEffect, useState } from "react";

export function useWebSocket<T>(url: string) {
  const [data, setData] = useState<T | null>(null);
  const [connected, setConnected] = useState(false);

  useEffect(() => {
    let socket: WebSocket | null = null;
    let retryTimer: number | null = null;
    let shouldReconnect = true;

    const connect = () => {
      socket = new WebSocket(url);
      socket.onopen = () => setConnected(true);
      socket.onclose = () => {
        setConnected(false);
        if (shouldReconnect) {
          retryTimer = window.setTimeout(connect, 2000);
        }
      };
      socket.onmessage = (event) => {
        setData(JSON.parse(event.data) as T);
      };
    };

    connect();

    return () => {
      shouldReconnect = false;
      if (retryTimer) {
        window.clearTimeout(retryTimer);
      }
      socket?.close();
    };
  }, [url]);

  return { data, connected };
}
