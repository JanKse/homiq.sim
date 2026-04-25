import { create } from 'zustand'

export interface SensorState {
  id: string
  type: 'temperature' | 'humidity' | 'binary' | 'power' | 'battery'
  name: string
  value: number | boolean
  unit?: string
}

// --- Backend message types (match FastAPI House / Timeline models) ---

export interface RoomServerState {
  name: string
  temperature: number
  humidity: number
  target_temperature: number
  heating_on: boolean
  window_open: boolean
  light_on: boolean
  light_brightness: number
  motion: boolean
  door_open: boolean
  door_locked: boolean
  fan_on: boolean
  co2_ppm: number
}

export interface HouseServerState {
  rooms: Record<string, RoomServerState>
  outdoor_temperature: number
  cloud_factor: number
  wind_speed: number
  water_leak: boolean
  power_outage: boolean
  fve_production: number
  house_consumption: number
  battery_soc: number
}

export interface TimelineServerState {
  sim_hour: number
  speed: number
  running: boolean
}

export interface ServerMessage {
  house: HouseServerState
  timeline: TimelineServerState
}

// --- Zustand store ---

export interface SimulatorState {
  // Raw server snapshot
  house: HouseServerState | null

  // Senzory
  sensors: Record<string, SensorState>

  // Simulácia
  simSpeed: number
  simRunning: boolean
  simTime: Date

  // Prostredie
  outsideTemp: number
  cloudiness: number
  wind: number

  // Akcie
  setSensor: (id: string, value: number | boolean) => void
  setSimSpeed: (speed: number) => void
  setSimRunning: (running: boolean) => void
  setSimTime: (time: Date) => void
  setOutsideTemp: (temp: number) => void
  setCloudiness: (cloudiness: number) => void
  setWind: (wind: number) => void
  updateFromServer: (data: ServerMessage) => void
}

function simHourToDate(simHour: number): Date {
  const d = new Date()
  d.setHours(Math.floor(simHour), Math.round((simHour % 1) * 60), 0, 0)
  return d
}

export const useSimulatorStore = create<SimulatorState>((set) => ({
  house: null,
  sensors: {},
  simSpeed: 1,
  simRunning: false,
  simTime: new Date(),
  outsideTemp: 15,
  cloudiness: 0.3,
  wind: 5,

  setSensor: (id, value) =>
    set((state) => ({
      sensors: {
        ...state.sensors,
        [id]: { ...state.sensors[id], value },
      },
    })),

  setSimSpeed: (simSpeed) => set({ simSpeed }),
  setSimRunning: (simRunning) => set({ simRunning }),
  setSimTime: (simTime) => set({ simTime }),
  setOutsideTemp: (outsideTemp) => set({ outsideTemp }),
  setCloudiness: (cloudiness) => set({ cloudiness }),
  setWind: (wind) => set({ wind }),

  updateFromServer: (data) =>
    set({
      house: data.house,
      outsideTemp: data.house.outdoor_temperature,
      cloudiness: data.house.cloud_factor,
      wind: data.house.wind_speed,
      simSpeed: data.timeline.speed,
      simRunning: data.timeline.running,
      simTime: simHourToDate(data.timeline.sim_hour),
    }),
}))
