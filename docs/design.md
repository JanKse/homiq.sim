# 07 — Simulátor domácnosti

> **Priorita:** Fáza 2 — po postavení fyzického dema
> **Stack:** Python (FastAPI + MQTT) backend + Vite / React / shadcn/ui frontend

## Účel

| Použitie | Popis |
|----------|-------|
| **Demo na diaľku** | Prezentácia zákazníkovi bez fyzického hardvéru (online call, konferencia) |
| **Interaktívne web demo** | Zákazník si skúsi smart dom na webe (homiq-systems.netlify.app) |
| **Testovanie automatizácií** | Overiť HA scenáre pred nasadením u klienta — bez reálnych zariadení |
| **Zrýchlený čas** | Simulácia celého dňa za 5 minút (FVE výroba, teploty, spotreba) |
| **Špeciálne scenáre** | Veci ťažké na predvedenie naživo — únik vody, výpadok prúdu, požiar |

## Architektúra

```text
┌─────────────────────┐                          ┌──────────────────┐
│  React SPA          │    WebSocket / REST       │  Python backend  │
│  (Vite + shadcn/ui) │  ◀═══════════════════▶    │  (FastAPI)       │
│                     │                           │                  │
│  - pôdorys (SVG)    │                           │  - MQTT klient   │
│  - ovládací panel   │                           │  - fyzika modely │
│  - timeline / čas   │                           │  - scenáre       │
│  - log              │                           │  - discovery     │
└─────────────────────┘                          └────────┬─────────┘
       Browser                                            │ MQTT
       (homiq-systems.netlify.app)                        ▼
                                                 ┌──────────────────┐
                                                 │  Home Assistant   │
                                                 │  (MQTT senzory)  │
                                                 │  Dashboard HA    │
                                                 └──────────────────┘
                                                         │
                                                    Docker kontajner
                                                    (na Proxmox stacku)
```

**Princíp:** Simulátor sa tvári ako reálne zariadenia — HA nevidí rozdiel medzi fyzickým Aqara senzorom a simulovaným MQTT senzorom.

## Komunikácia cez MQTT

### Simulátor → HA (senzory, stavy)

| MQTT Topic | Payload | Simuluje |
|------------|---------|----------|
| `homiq/sim/sensor/teplota_obyvacka/state` | `22.3` | Aqara teplomer |
| `homiq/sim/sensor/vlhkost_obyvacka/state` | `45` | Aqara vlhkomer |
| `homiq/sim/sensor/teplota_vonku/state` | `12.5` | Vonkajší senzor |
| `homiq/sim/binary_sensor/dvere_vstupne/state` | `ON` / `OFF` | Aqara dverový senzor |
| `homiq/sim/binary_sensor/pohyb_chodba/state` | `ON` / `OFF` | Aqara PIR senzor |
| `homiq/sim/binary_sensor/water_leak_kuchyna/state` | `ON` / `OFF` | Aqara water leak |
| `homiq/sim/sensor/fve_vyroba/state` | `3200` | FVE invertor (W) |
| `homiq/sim/sensor/spotreba_dom/state` | `1850` | Shelly Pro 3EM (W) |
| `homiq/sim/sensor/bateria_soc/state` | `72` | Batéria (%) |

### HA → Simulátor (príkazy)

| MQTT Topic | Payload | Akcia v simulátore |
|------------|---------|-------------------|
| `homiq/sim/light/obyvacka/set` | `{"state": "ON", "brightness": 200}` | Rozsvietiť na UI |
| `homiq/sim/switch/zasuvka_1/set` | `ON` / `OFF` | Zmeniť stav zásuvky |
| `homiq/sim/climate/termostat/set` | `{"temperature": 22}` | Nastaviť cieľovú teplotu |

### HA konfigurácia — MQTT Discovery

Simulátor pri štarte pošle MQTT Discovery správy → HA automaticky vytvorí entity:

```yaml
# Príklad: discovery message pre teplotný senzor
# Topic: homeassistant/sensor/sim_teplota_obyvacka/config
{
  "name": "Teplota obývačka (SIM)",
  "state_topic": "homiq/sim/sensor/teplota_obyvacka/state",
  "unit_of_measurement": "°C",
  "device_class": "temperature",
  "unique_id": "sim_teplota_obyvacka",
  "device": {
    "identifiers": ["homiq_sim"],
    "name": "HOMIQ Simulátor",
    "manufacturer": "HOMIQ-Systems",
    "model": "Home Simulator v1"
  }
}
```

## Web UI simulátora

### Hlavné prvky

1. **Pôdorys domu** — interaktívna SVG mapa
   - Klikni na dvere → otvoriť/zavrieť (→ MQTT → HA automatizácia reaguje)
   - Klikni na senzor → zobraziť hodnoty, nastaviť manuálne
   - Farba miestností podľa teploty

2. **Ovládací panel**
   - Slidery: teplota vonku, slnko (oblačnosť), vietor
   - Tlačidlá scenárov: "Ráno", "Odchod do práce", "Príchod domov", "Noc"
   - Tlačidlá havárií: "Únik vody", "Výpadok prúdu", "Otvorené okno v zime"

3. **Timeline / Rýchly čas**
   - Slider: rýchlosť simulácie (1× / 10× / 100× / 1000×)
   - Simulácia 24 hod → FVE krivka, spotreba, teploty podľa denného cyklu
   - Pauza / krokový režim

4. **Log**
   - Real-time výpis MQTT správ (čo sa posiela do HA)
   - Reakcie HA (automatizácie ktoré sa spustili)

### Tech stack

| Vrstva | Technológia | Dôvod |
|--------|------------|-------|
| **Frontend** | **Vite + React 19 + TypeScript** | Rýchly dev server, HMR, plne interaktívna SPA |
| UI komponenty | **shadcn/ui** (Radix + Tailwind) | Pekné slidery, buttony, karty, dialógy — bez vendor lock-in |
| Styling | **Tailwind CSS 4** | Utility-first, rýchly prototyping, dark mode out of the box |
| Pôdorys | **SVG** (interaktívny, React komponent) | Ľahké, škálovateľné, klikateľné |
| Grafy | **Recharts** | FVE krivka, spotreba, teploty — React-natívne grafy |
| WebSocket (FE) | `useWebSocket` hook | Real-time update UI z FastAPI backendu |
| **Backend** | **FastAPI** (Python) | Async, WebSocket podpora, REST API pre frontend |
| MQTT klient | **aiomqtt** (asyncio) | Natívny async MQTT, kompatibilný s FastAPI |
| Kontajner | **Docker** (multi-stage build) | Frontend build → static files, backend → Python container |

## Fyzikálne modely (jednoduché)

Simulátor by mal mať základné fyzikálne modely, aby dáta vyzerali realisticky:

### Teplota miestnosti

```text
T(t+1) = T(t) + k_heating × (T_target - T(t)) + k_outside × (T_outside - T(t)) + k_window × window_open
```

- `k_heating` — rýchlosť ohrevu (keď kúrenie beží)
- `k_outside` — tepelné straty cez steny
- `k_window` — extra straty pri otvorenom okne
- Výsledok: realistická krivka teploty, reakcia na kúrenie, počasie, okná

### FVE výroba

```text
P_fve(t) = P_peak × sin(π × (t - sunrise) / (sunset - sunrise)) × cloud_factor
```

- Zvonová krivka podľa dennej doby
- `cloud_factor` 0.0–1.0 (oblačnosť — nastaviteľné sliderom)
- `P_peak` — špičkový výkon (napr. 5 kWp)

### Spotreba domácnosti

```text
P_spotreba(t) = P_base + P_appliances(t) + random_noise
```

- `P_base` — základná spotreba (chladnička, standby) ~200-400W
- `P_appliances` — spotrebiče podľa scenára (rúra, práčka, EV nabíjanie)
- Realistický profil spotreby počas dňa

## Štruktúra projektu

```text
homiq-sim/
├── docker-compose.yml
├── README.md
│
├── backend/                     # Python (FastAPI)
│   ├── Dockerfile
│   ├── requirements.txt
│   ├── src/
│   │   ├── main.py              # FastAPI app + startup
│   │   ├── mqtt_client.py       # MQTT publish/subscribe
│   │   ├── discovery.py         # HA MQTT Discovery messages
│   │   ├── simulator/
│   │   │   ├── house.py         # Model domu (miestnosti, zariadenia)
│   │   │   ├── physics.py       # Fyzikálne modely (teplota, FVE)
│   │   │   ├── scenarios.py     # Predpripravené scenáre
│   │   │   └── timeline.py      # Rýchly čas, denný cyklus
│   │   └── api/
│   │       ├── routes.py        # REST API endpoints
│   │       └── websocket.py     # WebSocket pre real-time UI
│   └── tests/
│       ├── test_physics.py
│       └── test_mqtt.py
│
└── frontend/                    # React (Vite + shadcn/ui)
    ├── Dockerfile
    ├── package.json
    ├── vite.config.ts
    ├── tailwind.config.ts
    ├── components.json           # shadcn/ui config
    ├── tsconfig.json
    ├── public/
    │   └── floorplan.svg         # SVG pôdorys domu
    └── src/
        ├── main.tsx
        ├── App.tsx               # Routing, layout
        ├── hooks/
        │   ├── useWebSocket.ts   # WS spojenie na FastAPI
        │   └── useSimulator.ts   # Stav simulátora (Zustand / context)
        ├── components/
        │   ├── FloorPlan.tsx      # Interaktívny SVG pôdorys
        │   ├── ControlPanel.tsx   # Slidery, scenáre, havárie (shadcn)
        │   ├── Timeline.tsx       # Rýchly čas, play/pause
        │   ├── EnergyChart.tsx    # Recharts — FVE, spotreba, batéria
        │   ├── SensorCard.tsx     # Karta senzora (teplota, vlhkosť...)
        │   └── MqttLog.tsx        # Real-time MQTT log
        ├── lib/
        │   └── utils.ts           # shadcn/ui helpers
        └── styles/
            └── globals.css        # Tailwind base + shadcn theme
```

## Postup implementácie

### Backend (Python)

1. [ ] Základný FastAPI server + MQTT klient (publish senzorových dát)
2. [ ] MQTT Discovery — HA automaticky rozpozná simulované zariadenia
3. [ ] Fyzikálne modely — teplota, FVE, spotreba
4. [ ] REST API (stav simulátora, ovládanie zariadení, scenáre)
5. [ ] WebSocket endpoint — real-time push stavov do frontendu
6. [ ] Subscribe na HA príkazy — obojsmerná komunikácia

### Frontend (React + shadcn/ui)

7. [ ] Vite + React + shadcn/ui scaffold (`npm create vite`, `npx shadcn@latest init`)
8. [ ] WebSocket hook — pripojenie na FastAPI backend
9. [ ] Ovládací panel — shadcn slidery, tlačidlá scenárov/havárií
10. [ ] Interaktívny SVG pôdorys (React komponent, klikateľné zóny)
11. [ ] Energetické grafy — Recharts (FVE krivka, spotreba, batéria)
12. [ ] Timeline — slider rýchlosti, play/pause/krok
13. [ ] MQTT log — real-time výpis WebSocket správ

### Integrácia & deploy

14. [ ] Docker multi-stage build (frontend build → nginx, backend → Python)
15. [ ] docker-compose.yml (frontend + backend + MQTT broker)
16. [ ] Testovanie s reálnym HA dashboardom
17. [ ] Deploy na Proxmox stack
18. [ ] Demo video — simulátor v akcii
