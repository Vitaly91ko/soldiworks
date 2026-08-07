# SoldiWorks AI

Assistente AI personale per **PC Windows/Linux** e **Android**.  
Controlla il desktop, interagisce con **FreeCAD Parametric**, impara continuamente dalle istruzioni dell'utente e può essere monitorato e guidato in remoto dallo smartphone.

---

## Architettura

```
┌─────────────────────────────────────────────────────────────────┐
│  App Android (Flutter)                                           │
│  • Chat con AI       • Monitor schermo PC    • Gestione task     │
└──────────────────┬──────────────────────────────────────────────┘
                   │  HTTPS / WebSocket
┌──────────────────▼──────────────────────────────────────────────┐
│  Backend (FastAPI + SQLite)                                      │
│  • Auth JWT   • Chat API   • Task API   • Knowledge Base  • WS  │
└──────────────────┬──────────────────────────────────────────────┘
                   │  WebSocket
┌──────────────────▼──────────────────────────────────────────────┐
│  Agent PC (Python)                                               │
│  • Controllo desktop   • Integrazione FreeCAD   • Streaming      │
│  • Task loop   • Memoria locale   • Auto-apprendimento           │
└─────────────────────────────────────────────────────────────────┘
```

---

## Struttura del progetto

```
soldiworks/
├── pc_agent/              # Agente Python per il PC
│   ├── main.py
│   ├── requirements.txt
│   ├── .env.example
│   └── agent/
│       ├── ws_client.py          # WebSocket → backend
│       ├── task_runner.py        # Esecuzione task + loop domande
│       ├── desktop_controller.py # pyautogui + subprocess
│       ├── screen_streamer.py    # JPEG streaming
│       ├── freecad_agent.py      # Integrazione FreeCAD CLI
│       └── memory.py             # SQLite locale
│
├── backend/               # Server FastAPI
│   ├── main.py
│   ├── requirements.txt
│   ├── .env.example
│   └── app/
│       ├── database.py
│       ├── security.py           # JWT + bcrypt
│       ├── deps.py
│       ├── routers/
│       │   ├── auth.py           # POST /auth/register|login
│       │   ├── chat.py           # POST /chat/send|teach  GET /chat/history
│       │   ├── tasks.py          # POST /tasks/create  GET /tasks/list|{id}
│       │   ├── knowledge.py      # GET/POST /knowledge/*
│       │   └── ws.py             # WS /ws/agent  /ws/client
│       └── services/
│           ├── llm.py            # OpenAI / Ollama
│           └── knowledge_service.py
│
└── android_app/           # App Flutter
    ├── pubspec.yaml
    └── lib/
        ├── main.dart
        ├── services/
        │   ├── api_service.dart  # REST client
        │   └── ws_service.dart   # WebSocket + screen frames
        ├── screens/
        │   ├── login_screen.dart
        │   ├── main_screen.dart
        │   ├── chat_screen.dart
        │   ├── monitor_screen.dart
        │   └── tasks_screen.dart
        └── widgets/
            └── question_dialog.dart
```

---

## Avvio rapido

### 1. Backend

```bash
cd backend
cp .env.example .env
# Modifica .env: SECRET_KEY, AGENT_TOKEN, OPENAI_API_KEY (o OLLAMA_URL)
pip install -r requirements.txt
python main.py
```

Il server parte su `http://0.0.0.0:8000`.  
Documentazione API interattiva: `http://localhost:8000/docs`

### 2. Agent PC

```bash
cd pc_agent
cp .env.example .env
# Modifica .env: BACKEND_WS_URL, AGENT_TOKEN, FREECAD_BIN
pip install -r requirements.txt
python main.py
```

> **Windows**: installa `pyautogui` con `pip install pyautogui`  
> **Linux**: potrebbe richiedere `python3-tk` e `scrot` (`sudo apt install scrot`)

### 3. App Android

```bash
cd android_app
flutter pub get
# Modifica lib/services/api_service.dart → baseUrl con l'IP del tuo server
flutter run          # dispositivo/emulatore collegato
# oppure
flutter build apk --release
```

---

## Utilizzo

### Registra un utente (una tantum)
```bash
curl -X POST http://localhost:8000/auth/register \
  -H 'Content-Type: application/json' \
  -d '{"username":"vitaly","password":"la-tua-password"}'
```

### Chat / Insegnamento
Nell'app Android → tab **Chat**:
- Scrivi comandi in linguaggio naturale ("Crea un box 10x20x5 in FreeCAD")
- L'AI converte il messaggio in un task e lo invia all'agent PC
- Usa il pulsante **Insegna** per aggiungere conoscenze alla knowledge base

### Monitoraggio remoto
Tab **Monitor**: visualizza in tempo reale lo schermo del PC.  
Pulsante **Stop** per interrompere il task corrente.

### Task diretti
Tab **Tasks**: crea task JSON direttamente:
```json
{"action": "freecad_box", "params": {"length": 10, "width": 20, "height": 5}}
```

**Azioni disponibili:**

| Azione | Parametri |
|--------|-----------|
| `click` | `x`, `y`, `button` |
| `type` | `text`, `interval` |
| `hotkey` | `keys` (lista) |
| `shell` | `cmd`, `timeout` |
| `launch` | `cmd` (lista) |
| `freecad_box` | `length`, `width`, `height`, `output` |
| `freecad_cylinder` | `radius`, `height`, `output` |
| `freecad_macro` | `code` (Python FreeCAD), `output` |

---

## Auto-apprendimento

Ogni interazione (task, risposta, lezione) viene salvata nella knowledge base (SQLite).  
Prima di ogni risposta AI, il sistema recupera i documenti più rilevanti e li inietta come contesto nel prompt LLM → l'AI migliora continuamente con l'uso.

---

## LLM: OpenAI vs Ollama (privato)

| | OpenAI GPT-4o | Ollama (locale) |
|---|---|---|
| Privacy | Cloud | Locale |
| Costo | Pay-per-token | Gratuito |
| Velocità | Alta | Dipende dall'hardware |
| Setup | `OPENAI_API_KEY=sk-...` | `OLLAMA_URL=http://localhost:11434` |

---

## Sicurezza

- Tutte le API richiedono JWT ******
- Il WebSocket agent è protetto da `AGENT_TOKEN`
- Non esporre il backend su internet senza HTTPS (usa nginx + Let's Encrypt)
- Cambia `SECRET_KEY` e `AGENT_TOKEN` con valori casuali in produzione

---

## Licenza

MIT
