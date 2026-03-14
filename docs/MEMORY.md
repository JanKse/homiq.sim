# HOMIQ Simulator - Project Memory

## Project Overview
- Smart home simulator for HOMIQ-Systems brand (Phase 2)
- Three-tier: React SPA → Python FastAPI backend → Home Assistant (MQTT)
- Design doc: `docs/design.md` (Slovak)

## Tech Stack (Frontend)
- **Package manager:** pnpm
- **Framework:** Vite 8 + React 19 + TypeScript
- **Routing:** TanStack Router (file-based, `src/routes/`)
- **Data fetching:** TanStack React Query
- **UI:** shadcn/ui (Base UI / Radix) + Tailwind CSS 4
- **State:** TanStack (no Zustand — removed per user request)
- **Charts:** Recharts removed for now (user: "rechart zatial vynechaj")
- **Icons:** lucide-react
- **Font:** Geist Variable

## Key Paths
- `frontend/` — React SPA root
- `frontend/src/routes/__root.tsx` — Root layout
- `frontend/src/routes/index.tsx` — Home page
- `frontend/src/components/ui/` — shadcn/ui primitives (button, card, tabs, badge, slider, switch, separator, tooltip, scroll-area)
- `frontend/src/lib/utils.ts` — `cn()` utility
- `frontend/src/routeTree.gen.ts` — Auto-generated route tree (TanStack Router)
- `docs/design.md` — Full design specification

## Installed shadcn/ui Components
button, slider, card, tabs, badge, switch, separator, tooltip, scroll-area

## Setup Progress (Session 1)
1. Vite + React + TS scaffolded
2. All deps installed via pnpm
3. Removed: zustand, recharts
4. TanStack Router configured (file-based routing works)
5. shadcn/ui theme configured (light + dark mode, OKLCH colors)
6. Dev server runs on localhost:5173
7. TypeScript type-check passes

## What's NOT Built Yet (from design doc checklist)
- [ ] useWebSocket hook
- [ ] useSimulator hook (state management via TanStack)
- [ ] FloorPlan.tsx (interactive SVG)
- [ ] ControlPanel.tsx (sliders, scenario & emergency buttons)
- [ ] Timeline.tsx (simulation speed, play/pause)
- [ ] EnergyChart.tsx (PV, consumption, battery graphs — deferred, no Recharts)
- [ ] SensorCard.tsx
- [ ] MqttLog.tsx (real-time MQTT log)
- [ ] Docker / deployment

## Tech Stack (Backend)
- **Runtime:** Python 3.14, managed with `uv`
- **Framework:** FastAPI
- **MQTT:** aiomqtt (async)
- **Validation:** Pydantic + pydantic-settings
- **Server:** uvicorn
- **Config:** `pyproject.toml` (no requirements.txt)

## Backend Key Paths
- `backend/pyproject.toml` — project config + dependencies
- `backend/main.py` — entry point (`uv run uvicorn main:app --reload`)
- `backend/src/main.py` — FastAPI app + lifespan (MQTT connect/disconnect)
- `backend/src/mqtt_client.py` — MQTT publish/subscribe manager
- `backend/src/discovery.py` — HA MQTT Discovery messages (9 entities)
- `backend/src/simulator/house.py` — House + Room Pydantic models (5 rooms)
- `backend/src/simulator/physics.py` — Temperature, PV, consumption models
- `backend/src/simulator/scenarios.py` — 7 scenarios (morning, leave, arrive, night, 3 emergencies)
- `backend/src/simulator/timeline.py` — Simulation clock (1x–1000x speed)
- `backend/src/api/routes.py` — REST endpoints (/api/state, /api/scenario, /api/control, /api/timeline)
- `backend/src/api/websocket.py` — WebSocket /ws (real-time state push + MQTT publish)

## Backend Setup Progress
1. [x] pyproject.toml with all dependencies
2. [x] uv venv + uv sync (Python 3.14)
3. [x] FastAPI app with CORS + lifespan
4. [x] MQTT client (aiomqtt) with pub/sub
5. [x] HA MQTT Discovery (9 entities)
6. [x] House model (5 rooms, sensors, devices)
7. [x] Physics models (temperature, PV, consumption)
8. [x] Scenarios (7 predefined)
9. [x] Timeline (adjustable speed clock)
10. [x] REST API routes
11. [x] WebSocket endpoint with state broadcasting
12. [x] Import verification passes

## User Preferences
- Language: Slovak
- Package manager: pnpm
- Uses TanStack instead of Zustand for state
- Recharts deferred for later
