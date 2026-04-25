import { createFileRoute } from '@tanstack/react-router'
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'
import { ScrollArea } from '@/components/ui/scroll-area'
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs'
import { useEffect, useRef, useState } from 'react'
import { useWebSocket } from '@/hooks/useWebSocket'
import { type ServerMessage, type HouseServerState } from '@/stores/simulatorStore'

const WS_URL = (import.meta.env.VITE_WS_URL as string | undefined) ?? 'ws://localhost:8000/ws'
const MAX_ENTRIES = 200

interface WsEntry {
  id: number
  time: string
  payload: string
}

interface MqttEntry {
  id: number
  time: string
  direction: 'out' | 'in'
  topic: string
  payload: string
}

let _wsId = 0
let _mqttId = 0

function nowStr(): string {
  const d = new Date()
  return (
    d.getHours().toString().padStart(2, '0') +
    ':' +
    d.getMinutes().toString().padStart(2, '0') +
    ':' +
    d.getSeconds().toString().padStart(2, '0')
  )
}

function isServerMessage(data: unknown): data is ServerMessage {
  return (
    typeof data === 'object' &&
    data !== null &&
    'house' in data &&
    'timeline' in data
  )
}

/** Derive MQTT publish entries from state delta (mirrors publisher.py logic) */
function diffToMqtt(prev: HouseServerState, next: HouseServerState): MqttEntry[] {
  const time = nowStr()
  const entries: MqttEntry[] = []

  const numericTopics: Array<[string, number, number]> = [
    ['homiq/sim/sensor/teplota_vonku/state', prev.outdoor_temperature, next.outdoor_temperature],
    ['homiq/sim/sensor/fve_vyroba/state', prev.fve_production, next.fve_production],
    ['homiq/sim/sensor/spotreba_dom/state', prev.house_consumption, next.house_consumption],
    ['homiq/sim/sensor/bateria_soc/state', prev.battery_soc, next.battery_soc],
  ]

  const prevObyvacka = prev.rooms['obyvacka']
  const nextObyvacka = next.rooms['obyvacka']
  if (prevObyvacka && nextObyvacka) {
    numericTopics.push(['homiq/sim/sensor/teplota_obyvacka/state', prevObyvacka.temperature, nextObyvacka.temperature])
    numericTopics.push(['homiq/sim/sensor/vlhkost_obyvacka/state', prevObyvacka.humidity, nextObyvacka.humidity])
  }

  for (const [topic, pv, nv] of numericTopics) {
    if (Math.abs(pv - nv) >= 0.05) {
      entries.push({ id: ++_mqttId, time, direction: 'out', topic, payload: String(Math.round(nv * 10) / 10) })
    }
  }

  const prevChodba = prev.rooms['chodba']
  const nextChodba = next.rooms['chodba']
  const binaryTopics: Array<[string, boolean, boolean]> = [
    ['homiq/sim/binary_sensor/water_leak_kuchyna/state', prev.water_leak, next.water_leak],
  ]
  if (prevChodba && nextChodba) {
    binaryTopics.push(['homiq/sim/binary_sensor/pohyb_chodba/state', prevChodba.motion, nextChodba.motion])
    binaryTopics.push(['homiq/sim/binary_sensor/dvere_vstupne/state', prevChodba.door_open, nextChodba.door_open])
  }

  for (const [topic, pv, nv] of binaryTopics) {
    if (pv !== nv) {
      entries.push({ id: ++_mqttId, time, direction: 'out', topic, payload: nv ? 'ON' : 'OFF' })
    }
  }

  return entries
}

function addCapped<T>(prev: T[], next: T[]): T[] {
  const merged = [...prev, ...next]
  return merged.length > MAX_ENTRIES ? merged.slice(-MAX_ENTRIES) : merged
}

export const Route = createFileRoute('/log')({
  component: LogPage,
})

function LogPage() {
  const [wsEntries, setWsEntries] = useState<WsEntry[]>([])
  const [mqttEntries, setMqttEntries] = useState<MqttEntry[]>([])
  const prevHouseRef = useRef<HouseServerState | null>(null)
  const wsBottomRef = useRef<HTMLDivElement>(null)
  const mqttBottomRef = useRef<HTMLDivElement>(null)

  const { connected } = useWebSocket({
    url: WS_URL,
    onMessage: (data) => {
      const time = nowStr()

      // WS tab — raw frame
      const payload = typeof data === 'object' ? JSON.stringify(data) : String(data)
      setWsEntries((prev) => addCapped(prev, [{ id: ++_wsId, time, payload }]))

      // MQTT tab — derive from state diff
      if (isServerMessage(data)) {
        const prev = prevHouseRef.current
        if (prev) {
          const newEntries = diffToMqtt(prev, data.house)
          if (newEntries.length > 0) {
            setMqttEntries((prev) => addCapped(prev, newEntries))
          }
        }
        prevHouseRef.current = data.house
      }
    },
  })

  useEffect(() => { wsBottomRef.current?.scrollIntoView({ behavior: 'smooth' }) }, [wsEntries])
  useEffect(() => { mqttBottomRef.current?.scrollIntoView({ behavior: 'smooth' }) }, [mqttEntries])

  return (
    <div className="p-4 space-y-4 h-full flex flex-col">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold">Log</h1>
          <p className="text-muted-foreground">
            Real-time WebSocket a MQTT log
          </p>
        </div>
        <div className="flex items-center gap-1.5 text-xs">
          <span className={`size-2 rounded-full ${connected ? 'bg-green-500' : 'bg-red-500'}`} />
          <span className="text-muted-foreground">{connected ? 'Online' : 'Offline'}</span>
        </div>
      </div>

      <Tabs defaultValue="mqtt" className="flex-1 flex flex-col min-h-0">
        <TabsList className="w-fit">
          <TabsTrigger value="mqtt">MQTT → HA</TabsTrigger>
          <TabsTrigger value="ws">WebSocket raw</TabsTrigger>
        </TabsList>

        {/* MQTT tab */}
        <TabsContent value="mqtt" className="flex-1 min-h-0 mt-2">
          <Card className="h-full flex flex-col">
            <CardHeader>
              <CardTitle>MQTT správy</CardTitle>
              <CardDescription>
                {mqttEntries.length === 0
                  ? 'Čaká sa na zmeny stavu...'
                  : `${mqttEntries.length} správ (max ${MAX_ENTRIES})`}
              </CardDescription>
            </CardHeader>
            <CardContent className="flex-1 min-h-0">
              <ScrollArea className="h-[calc(100vh-340px)]">
                <div className="space-y-1 font-mono text-xs">
                  {mqttEntries.map((entry) => (
                    <div key={entry.id} className="flex items-start gap-2 rounded-md px-2 py-1 hover:bg-muted">
                      <Badge variant={entry.direction === 'out' ? 'default' : 'secondary'} className="shrink-0 text-xs">
                        {entry.direction === 'out' ? 'SIM→HA' : 'HA→SIM'}
                      </Badge>
                      <span className="text-muted-foreground shrink-0 tabular-nums">{entry.time}</span>
                      <span className="text-foreground break-all">{entry.topic}</span>
                      <span className="text-muted-foreground shrink-0 ml-auto">{entry.payload}</span>
                    </div>
                  ))}
                  <div ref={mqttBottomRef} />
                </div>
              </ScrollArea>
            </CardContent>
          </Card>
        </TabsContent>

        {/* WS raw tab */}
        <TabsContent value="ws" className="flex-1 min-h-0 mt-2">
          <Card className="h-full flex flex-col">
            <CardHeader>
              <CardTitle>WebSocket frames</CardTitle>
              <CardDescription>
                {wsEntries.length === 0
                  ? 'Čaká sa na správy...'
                  : `${wsEntries.length} frames (max ${MAX_ENTRIES})`}
              </CardDescription>
            </CardHeader>
            <CardContent className="flex-1 min-h-0">
              <ScrollArea className="h-[calc(100vh-340px)]">
                <div className="space-y-1 font-mono text-xs">
                  {wsEntries.map((entry) => (
                    <div key={entry.id} className="flex items-start gap-2 rounded-md px-2 py-1 hover:bg-muted">
                      <Badge variant="outline" className="shrink-0 text-xs">WS</Badge>
                      <span className="text-muted-foreground shrink-0 tabular-nums">{entry.time}</span>
                      <span className="text-foreground break-all">{entry.payload}</span>
                    </div>
                  ))}
                  <div ref={wsBottomRef} />
                </div>
              </ScrollArea>
            </CardContent>
          </Card>
        </TabsContent>
      </Tabs>
    </div>
  )
}
