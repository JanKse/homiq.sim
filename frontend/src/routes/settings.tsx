import { createFileRoute } from '@tanstack/react-router'
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from '@/components/ui/card'
import { Separator } from '@/components/ui/separator'

export const Route = createFileRoute('/settings')({
  component: SettingsPage,
})

function SettingsPage() {
  return (
    <div className="p-4 space-y-4 max-w-2xl">
      <div>
        <h1 className="text-2xl font-bold">Nastavenia</h1>
        <p className="text-muted-foreground">
          Konfigurácia simulátora a pripojenia
        </p>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Pripojenie k backendu</CardTitle>
          <CardDescription>
            WebSocket a REST API adresa FastAPI servera
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-3">
          <div>
            <label className="text-sm font-medium">WebSocket URL</label>
            <p className="text-sm text-muted-foreground">ws://localhost:8000/ws</p>
          </div>
          <Separator />
          <div>
            <label className="text-sm font-medium">REST API URL</label>
            <p className="text-sm text-muted-foreground">http://localhost:8000/api</p>
          </div>
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>Simulácia</CardTitle>
          <CardDescription>
            Predvolené hodnoty prostredia
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-3">
          <div className="flex justify-between">
            <span className="text-sm font-medium">Vonkajšia teplota</span>
            <span className="text-sm text-muted-foreground">15 °C</span>
          </div>
          <Separator />
          <div className="flex justify-between">
            <span className="text-sm font-medium">Oblačnosť</span>
            <span className="text-sm text-muted-foreground">30 %</span>
          </div>
          <Separator />
          <div className="flex justify-between">
            <span className="text-sm font-medium">Vietor</span>
            <span className="text-sm text-muted-foreground">5 km/h</span>
          </div>
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>MQTT</CardTitle>
          <CardDescription>
            Konfigurácia MQTT brokera
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-3">
          <div>
            <label className="text-sm font-medium">Broker</label>
            <p className="text-sm text-muted-foreground">mqtt://localhost:1883</p>
          </div>
          <Separator />
          <div>
            <label className="text-sm font-medium">Topic prefix</label>
            <p className="text-sm text-muted-foreground">homiq/sim/</p>
          </div>
        </CardContent>
      </Card>
    </div>
  )
}
