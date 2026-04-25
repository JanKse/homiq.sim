import { useCallback } from 'react'
import { useWebSocket } from './useWebSocket'
import { useSimulatorStore, type ServerMessage } from '@/stores/simulatorStore'

const WS_URL = (import.meta.env.VITE_WS_URL as string | undefined) ?? 'ws://localhost:8000/ws'

function isServerMessage(data: unknown): data is ServerMessage {
  return (
    typeof data === 'object' &&
    data !== null &&
    'house' in data &&
    'timeline' in data
  )
}

/**
 * Connects to the FastAPI WebSocket endpoint and streams simulator state
 * into the Zustand store.  Mount once at the app root.
 */
export function useSimulatorWebSocket() {
  const updateFromServer = useSimulatorStore((s) => s.updateFromServer)

  const onMessage = useCallback(
    (data: unknown) => {
      if (isServerMessage(data)) {
        updateFromServer(data)
      }
    },
    [updateFromServer],
  )

  return useWebSocket({ url: WS_URL, onMessage })
}
