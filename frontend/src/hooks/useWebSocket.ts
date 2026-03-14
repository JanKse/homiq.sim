import { useEffect, useRef, useCallback, useState } from 'react'

type MessageHandler = (data: unknown) => void

interface UseWebSocketOptions {
  url: string
  onMessage?: MessageHandler
  reconnectInterval?: number
}

export function useWebSocket({ url, onMessage, reconnectInterval = 3000 }: UseWebSocketOptions) {
  const wsRef = useRef<WebSocket | null>(null)
  const [connected, setConnected] = useState(false)

  const send = useCallback((data: unknown) => {
    if (wsRef.current?.readyState === WebSocket.OPEN) {
      wsRef.current.send(JSON.stringify(data))
    }
  }, [])

  useEffect(() => {
    let reconnectTimer: ReturnType<typeof setTimeout>

    function connect() {
      const ws = new WebSocket(url)
      wsRef.current = ws

      ws.onopen = () => setConnected(true)
      ws.onclose = () => {
        setConnected(false)
        reconnectTimer = setTimeout(connect, reconnectInterval)
      }
      ws.onmessage = (event) => {
        const data = JSON.parse(event.data)
        onMessage?.(data)
      }
    }

    connect()

    return () => {
      clearTimeout(reconnectTimer)
      wsRef.current?.close()
    }
  }, [url, reconnectInterval, onMessage])

  return { connected, send }
}
