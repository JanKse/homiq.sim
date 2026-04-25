import { useState, useCallback } from 'react'
import { cn } from '@/lib/utils'
import { type RoomServerState } from '@/stores/simulatorStore'
import { Thermometer, Droplets, Lightbulb, Wind, Footprints, DoorOpen, DoorClosed, CloudFog } from 'lucide-react'
import { Switch } from '@/components/ui/switch'
import { Button } from '@/components/ui/button'

const API = (import.meta.env.VITE_API_URL as string | undefined) ?? 'http://localhost:8000/api'

async function postRoom(path: string, body: Record<string, unknown>) {
  await fetch(`${API}${path}`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  })
}

// ─── Temperature → fill colour ───────────────────────────────────────────────

function tempToFill(t: number): string {
  // clamp to [15, 30]
  const v = Math.max(15, Math.min(30, t))
  // 15°C → blue, 21°C → green, 24°C → yellow, 30°C → red
  if (v < 18) return '#bfdbfe' // blue-200
  if (v < 21) return '#bbf7d0' // green-200
  if (v < 24) return '#d9f99d' // lime-200
  if (v < 27) return '#fef08a' // yellow-200
  return '#fca5a5'             // red-300
}

// ─── SVG room definitions ─────────────────────────────────────────────────────

interface RoomDef {
  id: string
  x: number
  y: number
  w: number
  h: number
  labelX: number
  labelY: number
}

const ROOM_DEFS: RoomDef[] = [
  { id: 'obyvacka', x: 5,   y: 5,   w: 215, h: 155, labelX: 112, labelY: 78 },
  { id: 'kuchyna',  x: 5,   y: 160, w: 215, h: 115, labelX: 112, labelY: 218 },
  { id: 'spalna',   x: 220, y: 5,   w: 175, h: 105, labelX: 307, labelY: 57  },
  { id: 'kupelna',  x: 220, y: 110, w: 175, h: 80,  labelX: 307, labelY: 150 },
  { id: 'chodba',   x: 220, y: 190, w: 175, h: 85,  labelX: 307, labelY: 232 },
]

// ─── Sub-components ───────────────────────────────────────────────────────────

interface RoomDetailProps {
  roomId: string
  room: RoomServerState
}

function RoomDetail({ roomId, room }: RoomDetailProps) {
  const setLight = useCallback((on: boolean) => postRoom(`/room/${roomId}/light`, { on, brightness: on ? 255 : 0 }), [roomId])
  const setWindow = useCallback((open: boolean) => postRoom(`/room/${roomId}/window`, { open }), [roomId])
  const setDoor = useCallback((open: boolean) => postRoom(`/room/${roomId}/door`, { open }), [roomId])
  const setMotion = useCallback((active: boolean) => postRoom(`/room/${roomId}/motion`, { active }), [roomId])
  const setTargetTemp = useCallback((t: number) => postRoom(`/room/${roomId}/heating`, { target_temperature: t }), [roomId])
  const setHeating = useCallback((on: boolean) => postRoom(`/room/${roomId}/heating`, { on }), [roomId])
  const setCo2 = useCallback((ppm: number) => postRoom(`/room/${roomId}/co2`, { co2_ppm: ppm }), [roomId])
  const setFan = useCallback((on: boolean) => postRoom(`/room/${roomId}/fan`, { on }), [roomId])

  return (
    <div className="grid grid-cols-2 gap-x-6 gap-y-2 text-sm p-3 bg-muted/50 rounded-md">
      <div className="col-span-2 font-semibold text-base mb-1">{room.name}</div>

      {/* Read-only sensors */}
      <div className="flex items-center gap-1.5">
        <Thermometer className="size-4 text-orange-500 shrink-0" />
        <span className="text-muted-foreground">Teplota</span>
      </div>
      <span className="font-medium text-right">{room.temperature.toFixed(1)} °C</span>

      <div className="flex items-center gap-1.5">
        <Thermometer className="size-4 text-blue-400 shrink-0" />
        <span className="text-muted-foreground">Cieľová</span>
      </div>
      <div className="flex items-center justify-end gap-1">
        <Button size="icon" variant="outline" className="size-5 text-xs" onClick={() => setTargetTemp(Math.max(10, room.target_temperature - 0.5))}>−</Button>
        <span className="font-medium w-12 text-center">{room.target_temperature.toFixed(1)} °C</span>
        <Button size="icon" variant="outline" className="size-5 text-xs" onClick={() => setTargetTemp(Math.min(30, room.target_temperature + 0.5))}>+</Button>
      </div>

      <div className="flex items-center gap-1.5">
        <Thermometer className={cn('size-4 shrink-0', room.heating_on ? 'text-red-500' : 'text-muted-foreground')} />
        <span className="text-muted-foreground">Kúrenie</span>
      </div>
      <div className="flex items-center justify-end gap-2">
        <span className="text-xs text-muted-foreground">{room.heating_on ? 'Zap' : 'Vyp'}</span>
        <Switch checked={room.heating_on} onCheckedChange={(v) => setHeating(v)} />
      </div>

      <div className="flex items-center gap-1.5">
        <Droplets className="size-4 text-blue-500 shrink-0" />
        <span className="text-muted-foreground">Vlhkosť</span>
      </div>
      <span className="font-medium text-right">{room.humidity.toFixed(0)} %</span>

      <div className="flex items-center gap-1.5">
        <CloudFog className="size-4 text-green-600 shrink-0" />
        <span className="text-muted-foreground">CO₂</span>
      </div>
      <div className="flex items-center justify-end gap-1">
        <Button size="icon" variant="outline" className="size-5 text-xs" onClick={() => setCo2(Math.max(400, room.co2_ppm - 50))}>−</Button>
        <span className="font-medium w-14 text-center">{Math.round(room.co2_ppm)} ppm</span>
        <Button size="icon" variant="outline" className="size-5 text-xs" onClick={() => setCo2(Math.min(3000, room.co2_ppm + 50))}>+</Button>
      </div>

      <div className="flex items-center gap-1.5">
        <Wind className={cn('size-4 shrink-0', room.fan_on ? 'text-sky-500' : 'text-muted-foreground')} />
        <span className="text-muted-foreground">Ventilátor</span>
      </div>
      <div className="flex items-center justify-end gap-2">
        <span className="text-xs text-muted-foreground">{room.fan_on ? 'Zap' : 'Vyp'}</span>
        <Switch checked={room.fan_on} onCheckedChange={(v) => setFan(v)} />
      </div>

      {/* Controllable switches */}
      <div className="flex items-center gap-1.5">
        <Lightbulb className={cn('size-4 shrink-0', room.light_on ? 'text-yellow-400' : 'text-muted-foreground')} />
        <span className="text-muted-foreground">Svetlo</span>
      </div>
      <div className="flex items-center justify-end gap-2">
        <span className="text-xs text-muted-foreground">{room.light_on ? 'Zap' : 'Vyp'}</span>
        <Switch checked={room.light_on} onCheckedChange={(v) => setLight(v)} />
      </div>

      <div className="flex items-center gap-1.5">
        <Wind className={cn('size-4 shrink-0', room.window_open ? 'text-cyan-500' : 'text-muted-foreground')} />
        <span className="text-muted-foreground">Okno</span>
      </div>
      <div className="flex items-center justify-end gap-2">
        <span className="text-xs text-muted-foreground">{room.window_open ? 'Otvorené' : 'Zatvorené'}</span>
        <Switch checked={room.window_open} onCheckedChange={(v) => setWindow(v)} />
      </div>

      {roomId === 'chodba' && (
        <>
          <div className="flex items-center gap-1.5">
            {room.door_open
              ? <DoorOpen className="size-4 text-green-500 shrink-0" />
              : <DoorClosed className="size-4 text-muted-foreground shrink-0" />}
            <span className="text-muted-foreground">Dvere</span>
          </div>
          <div className="flex items-center justify-end gap-2">
            <span className="text-xs text-muted-foreground">{room.door_open ? 'Otvorené' : 'Zatvorené'}</span>
            <Switch checked={room.door_open} onCheckedChange={(v) => setDoor(v)} />
          </div>

          <div className="flex items-center gap-1.5">
            <Footprints className={cn('size-4 shrink-0', room.motion ? 'text-purple-500' : 'text-muted-foreground')} />
            <span className="text-muted-foreground">Pohyb</span>
          </div>
          <div className="flex items-center justify-end gap-2">
            <span className="text-xs text-muted-foreground">{room.motion ? 'Detekovaný' : 'Žiadny'}</span>
            <Switch checked={room.motion} onCheckedChange={(v) => setMotion(v)} />
          </div>
        </>
      )}
    </div>
  )
}

// ─── Status icons inside SVG room ────────────────────────────────────────────

interface RoomIconsProps {
  room: RoomServerState
  cx: number
  cy: number
}

function RoomStatusText({ room, cx, cy }: RoomIconsProps) {
  const icons: string[] = []
  if (room.light_on) icons.push('💡')
  if (room.motion) icons.push('🚶')
  if (room.window_open) icons.push('🪟')
  if (room.door_open) icons.push('🚪')
  if (room.heating_on) icons.push('🔥')
  return (
    <text
      x={cx}
      y={cy + 18}
      textAnchor="middle"
      fontSize="11"
      className="select-none pointer-events-none"
    >
      {icons.join(' ')}
    </text>
  )
}

// ─── Main component ───────────────────────────────────────────────────────────

interface FloorPlanProps {
  rooms: Record<string, RoomServerState>
  className?: string
}

export function FloorPlan({ rooms, className }: FloorPlanProps) {
  const [selectedId, setSelectedId] = useState<string | null>(null)

  const selectedRoom = selectedId ? rooms[selectedId] : null
  const selectedDef = selectedId ? ROOM_DEFS.find((d) => d.id === selectedId) : null

  return (
    <div className={cn('flex flex-col gap-3', className)}>
      <svg
        viewBox="0 0 400 280"
        className="w-full h-auto rounded-md border bg-background"
        role="img"
        aria-label="Pôdorys domu"
      >
        {/* Outer wall */}
        <rect x={5} y={5} width={390} height={270} rx={4}
          className="fill-muted stroke-border" strokeWidth={2} />

        {ROOM_DEFS.map((def) => {
          const room = rooms[def.id]
          const isSelected = selectedId === def.id
          const fill = room ? tempToFill(room.temperature) : '#f1f5f9'

          return (
            <g
              key={def.id}
              onClick={() => setSelectedId(isSelected ? null : def.id)}
              className="cursor-pointer"
            >
              <rect
                x={def.x}
                y={def.y}
                width={def.w}
                height={def.h}
                fill={fill}
                className={cn(
                  'stroke-border transition-all duration-200',
                  isSelected && 'stroke-primary stroke-2',
                )}
                strokeWidth={isSelected ? 2.5 : 1}
                rx={2}
              />

              {/* Room name */}
              <text
                x={def.labelX}
                y={def.labelY}
                textAnchor="middle"
                fontSize="12"
                fontWeight={isSelected ? '700' : '500'}
                className="select-none pointer-events-none fill-foreground"
              >
                {room?.name ?? def.id}
              </text>

              {/* Temperature */}
              {room && (
                <text
                  x={def.labelX}
                  y={def.labelY + 14}
                  textAnchor="middle"
                  fontSize="10"
                  className="select-none pointer-events-none fill-muted-foreground"
                >
                  {room.temperature.toFixed(1)} °C
                </text>
              )}

              {/* Status icons */}
              {room && (
                <RoomStatusText room={room} cx={def.labelX} cy={def.labelY + 16} />
              )}
            </g>
          )
        })}


      </svg>

      {/* Room detail panel */}
      {selectedRoom && selectedDef && (
        <RoomDetail roomId={selectedDef.id} room={selectedRoom} />
      )}

      {!selectedRoom && (
        <p className="text-xs text-muted-foreground text-center">
          Klikni na miestnosť pre zobrazenie detailov
        </p>
      )}
    </div>
  )
}
