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

export const Route = createFileRoute('/log')({
  component: LogPage,
})

const exampleLogs = [
  {
    time: '—',
    topic: 'homiq/sim/sensor/teplota_obyvacka/state',
    payload: '22.3',
    direction: 'out' as const,
  },
  {
    time: '—',
    topic: 'homiq/sim/binary_sensor/dvere_vstupne/state',
    payload: 'OFF',
    direction: 'out' as const,
  },
  {
    time: '—',
    topic: 'homiq/sim/light/obyvacka/set',
    payload: '{"state":"ON","brightness":200}',
    direction: 'in' as const,
  },
]

function LogPage() {
  return (
    <div className="p-4 space-y-4 h-full flex flex-col">
      <div>
        <h1 className="text-2xl font-bold">MQTT Log</h1>
        <p className="text-muted-foreground">
          Real-time výpis MQTT správ medzi simulátorom a Home Assistant
        </p>
      </div>

      <Card className="flex-1 flex flex-col min-h-0">
        <CardHeader>
          <CardTitle>Správy</CardTitle>
          <CardDescription>
            Čaká sa na pripojenie k backendu...
          </CardDescription>
        </CardHeader>
        <CardContent className="flex-1 min-h-0">
          <ScrollArea className="h-[calc(100vh-280px)]">
            <div className="space-y-1 font-mono text-sm">
              {exampleLogs.map((log, i) => (
                <div
                  key={i}
                  className="flex items-start gap-2 rounded-md px-2 py-1 hover:bg-muted"
                >
                  <Badge
                    variant={log.direction === 'out' ? 'default' : 'secondary'}
                    className="shrink-0 text-xs"
                  >
                    {log.direction === 'out' ? 'SIM→HA' : 'HA→SIM'}
                  </Badge>
                  <span className="text-muted-foreground shrink-0">
                    {log.time}
                  </span>
                  <span className="text-foreground break-all">{log.topic}</span>
                  <span className="text-muted-foreground break-all ml-auto">
                    {log.payload}
                  </span>
                </div>
              ))}
              <div className="text-center text-muted-foreground py-8">
                Čaká sa na WebSocket pripojenie...
              </div>
            </div>
          </ScrollArea>
        </CardContent>
      </Card>
    </div>
  )
}
