import { createFileRoute } from '@tanstack/react-router'
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from '@/components/ui/card'
import { Zap, Battery, TrendingUp } from 'lucide-react'
import { useSimulatorStore } from '@/stores/simulatorStore'

export const Route = createFileRoute('/energy')({
  component: EnergyPage,
})

function EnergyPage() {
  const house = useSimulatorStore((s) => s.house)

  const fve = house ? Math.round(house.fve_production) : null
  const consumption = house ? Math.round(house.house_consumption) : null
  const soc = house ? house.battery_soc.toFixed(0) : null

  return (
    <div className="p-4 space-y-4">
      <div>
        <h1 className="text-2xl font-bold">Energia</h1>
        <p className="text-muted-foreground">
          FVE výroba, spotreba domácnosti a stav batérie
        </p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <Card>
          <CardHeader className="flex flex-row items-center gap-2">
            <Zap className="size-5 text-yellow-500" />
            <div>
              <CardTitle>FVE výroba</CardTitle>
              <CardDescription>Aktuálna produkcia</CardDescription>
            </div>
          </CardHeader>
          <CardContent>
            <p className="text-3xl font-bold">{fve !== null ? `${fve} W` : '—'}</p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center gap-2">
            <TrendingUp className="size-5 text-red-500" />
            <div>
              <CardTitle>Spotreba</CardTitle>
              <CardDescription>Aktuálna spotreba domu</CardDescription>
            </div>
          </CardHeader>
          <CardContent>
            <p className="text-3xl font-bold">{consumption !== null ? `${consumption} W` : '—'}</p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center gap-2">
            <Battery className="size-5 text-green-500" />
            <div>
              <CardTitle>Batéria</CardTitle>
              <CardDescription>Stav nabitia</CardDescription>
            </div>
          </CardHeader>
          <CardContent>
            <p className="text-3xl font-bold">{soc !== null ? `${soc} %` : '—'}</p>
          </CardContent>
        </Card>
      </div>

      <Card className="min-h-[300px]">
        <CardHeader>
          <CardTitle>Energetické grafy</CardTitle>
          <CardDescription>
            Denný priebeh FVE výroby, spotreby a stavu batérie
          </CardDescription>
        </CardHeader>
        <CardContent className="flex items-center justify-center h-[240px] text-muted-foreground">
          Recharts grafy — v príprave
        </CardContent>
      </Card>
    </div>
  )
}
