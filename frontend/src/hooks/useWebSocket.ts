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
  // Stable ref so onMessage changes never retrigger the effect
  const onMessageRef = useRef<MessageHandler | undefined>(onMessage)
  useEffect(() => { onMessageRef.current = onMessage })

  const send = useCallback((data: unknown) => {
    if (wsRef.current?.readyState === WebSocket.OPEN) {
      wsRef.current.send(JSON.stringify(data))
    }
  }, [])

  useEffect(() => {
    let reconnectTimer: ReturnType<typeof setTimeout>
    let destroyed = false

    function connect() {
      if (destroyed) return
      const ws = new WebSocket(url)
      wsRef.current = ws

      ws.onopen = () => {
        if (!destroyed) setConnected(true)
      }
      ws.onclose = () => {
        if (destroyed) return
        setConnected(false)
        reconnectTimer = setTimeout(connect, reconnectInterval)
      }
      ws.onerror = () => { /* error surfaced via onclose */ }
      ws.onmessage = (event: MessageEvent<string>) => {
        if (destroyed) return
        try {
          const data: unknown = JSON.parse(event.data)
          onMessageRef.current?.(data)
        } catch {
          // ignore malformed frames
        }
      }
    }

    connect()

    return () => {
      destroyed = true
      clearTimeout(reconnectTimer)
      const ws = wsRef.current
      wsRef.current = null
      if (ws) {
        ws.onopen = null
        ws.onclose = null
        ws.onerror = null
        ws.onmessage = null
        ws.close()
      }
    }
  // onMessage intentionally excluded — handled via ref
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [url, reconnectInterval])

  return { connected, send }
}
