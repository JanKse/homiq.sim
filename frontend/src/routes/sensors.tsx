import { createFileRoute } from '@tanstack/react-router'
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from '@/components/ui/card'
import { Thermometer, Droplets, Zap, Battery } from 'lucide-react'

export const Route = createFileRoute('/sensors')({
  component: SensorsPage,
})

const sensorCategories = [
  {
    label: 'Teplota',
    icon: Thermometer,
    sensors: [
      { name: 'Obývačka', value: '—', unit: '°C' },
      { name: 'Spálňa', value: '—', unit: '°C' },
      { name: 'Kuchyňa', value: '—', unit: '°C' },
      { name: 'Vonku', value: '—', unit: '°C' },
    ],
  },
  {
    label: 'Vlhkosť',
    icon: Droplets,
    sensors: [
      { name: 'Obývačka', value: '—', unit: '%' },
      { name: 'Kúpeľňa', value: '—', unit: '%' },
    ],
  },
  {
    label: 'Energia',
    icon: Zap,
    sensors: [
      { name: 'FVE výroba', value: '—', unit: 'W' },
      { name: 'Spotreba domu', value: '—', unit: 'W' },
    ],
  },
  {
    label: 'Batéria',
    icon: Battery,
    sensors: [{ name: 'SoC', value: '—', unit: '%' }],
  },
]

function SensorsPage() {
  return (
    <div className="p-4 space-y-4">
      <div>
        <h1 className="text-2xl font-bold">Senzory</h1>
        <p className="text-muted-foreground">
          Prehľad všetkých simulovaných senzorov
        </p>
      </div>

      {sensorCategories.map((category) => (
        <div key={category.label} className="space-y-2">
          <h2 className="text-lg font-semibold flex items-center gap-2">
            <category.icon className="size-5" />
            {category.label}
          </h2>
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
            {category.sensors.map((sensor) => (
              <Card key={sensor.name} size="sm">
                <CardHeader>
                  <CardDescription>{sensor.name}</CardDescription>
                </CardHeader>
                <CardContent>
                  <p className="text-2xl font-bold">
                    {sensor.value}{' '}
                    <span className="text-sm font-normal text-muted-foreground">
                      {sensor.unit}
                    </span>
                  </p>
                </CardContent>
              </Card>
            ))}
          </div>
        </div>
      ))}
    </div>
  )
}
