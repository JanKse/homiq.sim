import { createFileRoute } from '@tanstack/react-router'
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'

export const Route = createFileRoute('/')({
  component: Index,
})

function Index() {
  return (
    <div className="h-full p-4 space-y-4">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold">Prehľad</h1>
          <p className="text-muted-foreground">
            Simulátor smart domácnosti HOMIQ
          </p>
        </div>
        <Badge variant="outline">Offline</Badge>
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
          <CardContent className="flex items-center justify-center h-[320px] text-muted-foreground">
            SVG pôdorys — v príprave
          </CardContent>
        </Card>

        {/* Ovládací panel — 1 stĺpec */}
        <Card>
          <CardHeader>
            <CardTitle>Ovládací panel</CardTitle>
            <CardDescription>Prostredie a scenáre</CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="space-y-2">
              <h3 className="text-sm font-medium">Prostredie</h3>
              <div className="space-y-1 text-sm text-muted-foreground">
                <div className="flex justify-between">
                  <span>Teplota vonku</span>
                  <span>15 °C</span>
                </div>
                <div className="flex justify-between">
                  <span>Oblačnosť</span>
                  <span>30 %</span>
                </div>
                <div className="flex justify-between">
                  <span>Vietor</span>
                  <span>5 km/h</span>
                </div>
              </div>
            </div>

            <div className="space-y-2">
              <h3 className="text-sm font-medium">Scenáre</h3>
              <p className="text-sm text-muted-foreground">
                Ráno, Odchod, Príchod, Noc
              </p>
            </div>

            <div className="space-y-2">
              <h3 className="text-sm font-medium text-destructive">Havárie</h3>
              <p className="text-sm text-muted-foreground">
                Únik vody, Výpadok prúdu, Otvorené okno
              </p>
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Timeline strip */}
      <Card>
        <CardHeader>
          <CardTitle>Timeline</CardTitle>
          <CardDescription>
            Rýchlosť simulácie a ovládanie času
          </CardDescription>
        </CardHeader>
        <CardContent className="flex items-center gap-4">
          <span className="text-sm text-muted-foreground">⏸ Pozastavené</span>
          <span className="text-sm">Rýchlosť: 1×</span>
          <span className="text-sm text-muted-foreground ml-auto">
            Čas simulácie: —
          </span>
        </CardContent>
      </Card>
    </div>
  )
}
