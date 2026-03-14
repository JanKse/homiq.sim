import { create } from 'zustand'

export interface SensorState {
  id: string
  type: 'temperature' | 'humidity' | 'binary' | 'power' | 'battery'
  name: string
  value: number | boolean
  unit?: string
}

export interface SimulatorState {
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
  updateFromServer: (data: Partial<SimulatorState>) => void
}

export const useSimulatorStore = create<SimulatorState>((set) => ({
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

  updateFromServer: (data) => set((state) => ({ ...state, ...data })),
}))
