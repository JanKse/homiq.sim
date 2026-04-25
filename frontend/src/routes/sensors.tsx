import { createFileRoute } from '@tanstack/react-router'
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
} from '@/components/ui/card'
import { Thermometer, Droplets, Zap, Battery } from 'lucide-react'
import { useSimulatorStore } from '@/stores/simulatorStore'

export const Route = createFileRoute('/sensors')({
  component: SensorsPage,
})

function SensorsPage() {
  const house = useSimulatorStore((s) => s.house)
  const outsideTemp = useSimulatorStore((s) => s.outsideTemp)

  const tempSensors = house
    ? [
        ...Object.entries(house.rooms).map(([, room]) => ({
          name: room.name,
          value: room.temperature.toFixed(1),
          unit: '°C',
        })),
        { name: 'Vonku', value: outsideTemp.toFixed(1), unit: '°C' },
      ]
    : [
        { name: 'Obývačka', value: '—', unit: '°C' },
        { name: 'Spálňa', value: '—', unit: '°C' },
        { name: 'Kuchyňa', value: '—', unit: '°C' },
        { name: 'Vonku', value: '—', unit: '°C' },
      ]

  const humiditySensors = house
    ? Object.entries(house.rooms).map(([, room]) => ({
        name: room.name,
        value: room.humidity.toFixed(0),
        unit: '%',
      }))
    : [
        { name: 'Obývačka', value: '—', unit: '%' },
        { name: 'Kúpeľňa', value: '—', unit: '%' },
      ]

  const energySensors = house
    ? [
        { name: 'FVE výroba', value: Math.round(house.fve_production).toString(), unit: 'W' },
        { name: 'Spotreba domu', value: Math.round(house.house_consumption).toString(), unit: 'W' },
      ]
    : [
        { name: 'FVE výroba', value: '—', unit: 'W' },
        { name: 'Spotreba domu', value: '—', unit: 'W' },
      ]

  const batterySensors = house
    ? [{ name: 'SoC', value: house.battery_soc.toFixed(0), unit: '%' }]
    : [{ name: 'SoC', value: '—', unit: '%' }]

  const sensorCategories = [
    { label: 'Teplota', icon: Thermometer, sensors: tempSensors },
    { label: 'Vlhkosť', icon: Droplets, sensors: humiditySensors },
    { label: 'Energia', icon: Zap, sensors: energySensors },
    { label: 'Batéria', icon: Battery, sensors: batterySensors },
  ]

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
