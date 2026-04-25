import { createFileRoute } from '@tanstack/react-router'
import { useState } from 'react'
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Slider } from '@/components/ui/slider'
import { useSimulatorStore } from '@/stores/simulatorStore'
import { FloorPlan } from '@/components/FloorPlan'

export const Route = createFileRoute('/')({
  component: Index,
})

const API = import.meta.env.VITE_API_URL ?? 'http://localhost:8000/api'

function post(path: string) {
  return fetch(`${API}${path}`, { method: 'POST' })
}

function Index() {
  const house = useSimulatorStore((s) => s.house)
  const outsideTemp = useSimulatorStore((s) => s.outsideTemp)
  const cloudiness = useSimulatorStore((s) => s.cloudiness)
  const wind = useSimulatorStore((s) => s.wind)
  const simRunning = useSimulatorStore((s) => s.simRunning)
  const simSpeed = useSimulatorStore((s) => s.simSpeed)
  const simTime = useSimulatorStore((s) => s.simTime)

  // Local slider state (synced to server on commit via onValueCommit)
  const [tempVal, setTempVal] = useState<number>(outsideTemp)
  const [cloudVal, setCloudVal] = useState<number>(cloudiness * 100)
  const [windVal, setWindVal] = useState<number>(wind)

  function extractFirst(v: number | readonly number[]): number {
    return Array.isArray(v) ? (v as number[])[0] : (v as number)
  }

  const simHour = simTime.getHours().toString().padStart(2, '0') + ':' + simTime.getMinutes().toString().padStart(2, '0')

  return (
    <div className="h-full p-4 space-y-4">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold">Prehľad</h1>
          <p className="text-muted-foreground">
            Simulátor smart domácnosti HOMIQ
          </p>
        </div>
        <Badge variant={house ? 'default' : 'outline'}>
          {house ? 'Online' : 'Offline'}
        </Badge>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        {/* Pôdorys domu — zaberá 2 stĺpce */}
        <Card className="lg:col-span-2 min-h-[400px]">
          <CardHeader>
            <CardTitle>Pôdorys domu</CardTitle>
            <CardDescription>
              Interaktívna SVG mapa — klikni na miestnosť alebo senzor
            </CardDescription>
          </CardHeader>
          <CardContent className="p-3">
            {house ? (
              <FloorPlan rooms={house.rooms} />
            ) : (
              <div className="flex items-center justify-center h-[320px] text-muted-foreground">
                Čaká sa na pripojenie k backendu...
              </div>
            )}
          </CardContent>
        </Card>

        {/* Ovládací panel — 1 stĺpec */}
        <Card>
          <CardHeader>
            <CardTitle>Ovládací panel</CardTitle>
            <CardDescription>Prostredie a scenáre</CardDescription>
          </CardHeader>
          <CardContent className="space-y-5">
            {/* Prostredie */}
            <div className="space-y-3">
              <h3 className="text-sm font-medium">Prostredie</h3>

              <div className="space-y-1">
                <div className="flex justify-between text-xs text-muted-foreground">
                  <span>Teplota vonku</span>
                  <span>{tempVal.toFixed(1)} °C</span>
                </div>
                <Slider
                  min={-20} max={40} step={0.5}
                  value={[tempVal]}
                  onValueChange={(v) => setTempVal(extractFirst(v))}
                  onValueCommitted={(v) => post(`/control/outdoor-temp?value=${extractFirst(v)}`)}
                />
              </div>

              <div className="space-y-1">
                <div className="flex justify-between text-xs text-muted-foreground">
                  <span>Oblačnosť</span>
                  <span>{Math.round(cloudVal)} %</span>
                </div>
                <Slider
                  min={0} max={100} step={1}
                  value={[cloudVal]}
                  onValueChange={(v) => setCloudVal(extractFirst(v))}
                  onValueCommitted={(v) => post(`/control/cloud-factor?value=${(extractFirst(v) / 100).toFixed(2)}`)}
                />
              </div>

              <div className="space-y-1">
                <div className="flex justify-between text-xs text-muted-foreground">
                  <span>Vietor</span>
                  <span>{windVal.toFixed(0)} km/h</span>
                </div>
                <Slider
                  min={0} max={100} step={1}
                  value={[windVal]}
                  onValueChange={(v) => setWindVal(extractFirst(v))}
                  onValueCommitted={(v) => post(`/control/wind?value=${extractFirst(v)}`)}
                />
              </div>
            </div>

            {/* Scenáre */}
            <div className="space-y-2">
              <h3 className="text-sm font-medium">Scenáre</h3>
              <div className="grid grid-cols-2 gap-1.5">
                {[
                  { key: 'morning', label: 'Ráno' },
                  { key: 'leave', label: 'Odchod' },
                  { key: 'arrive', label: 'Príchod' },
                  { key: 'night', label: 'Noc' },
                ].map(({ key, label }) => (
                  <Button key={key} variant="outline" size="sm"
                    onClick={() => post(`/scenario/${key}`)}>
                    {label}
                  </Button>
                ))}
              </div>
            </div>

            {/* Havárie */}
            <div className="space-y-2">
              <h3 className="text-sm font-medium text-destructive">Havárie</h3>
              <div className="grid grid-cols-1 gap-1.5">
                {[
                  { key: 'water_leak', label: '💧 Únik vody' },
                  { key: 'power_outage', label: '⚡ Výpadok prúdu' },
                  { key: 'window_winter', label: '🥶 Okno v zime' },
                ].map(({ key, label }) => (
                  <Button key={key} variant="destructive" size="sm"
                    onClick={() => post(`/scenario/${key}`)}>
                    {label}
                  </Button>
                ))}
              </div>
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Timeline strip */}
      <Card>
        <CardHeader className="pb-2">
          <CardTitle>Timeline</CardTitle>
          <CardDescription>Rýchlosť simulácie a ovládanie času</CardDescription>
        </CardHeader>
        <CardContent className="flex flex-wrap items-center gap-3">
          {/* Play / Pause */}
          <Button size="sm" variant="outline"
            onClick={() => post(simRunning ? '/timeline/pause' : '/timeline/start')}>
            {simRunning ? '⏸ Pauza' : '▶ Spustiť'}
          </Button>

          {/* Speed */}
          <div className="flex items-center gap-1">
            <span className="text-xs text-muted-foreground mr-1">Rýchlosť:</span>
            {[1, 10, 100, 1000].map((s) => (
              <Button key={s} size="sm"
                variant={simSpeed === s ? 'default' : 'outline'}
                className="w-14"
                onClick={() => post(`/timeline/speed?speed=${s}`)}>
                {s}×
              </Button>
            ))}
          </div>

          <span className="text-sm text-muted-foreground ml-auto">
            Čas simulácie: <span className="font-medium text-foreground">{house ? simHour : '—'}</span>
          </span>
        </CardContent>
      </Card>
    </div>
  )
}
