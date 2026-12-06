# AgriSmart AI — AI-Powered Smart Agriculture & Sustainability Platform

AgriSmart AI is a modular, farmer-friendly web platform built for small and marginal farmers in India. It brings together universal vegetable leaf symptom screening with organic & bio-fertilizer guidance, ESP32 soil-moisture monitoring, all-India weather risk advisories, APMC mandi price intelligence, and a multilingual AI assistant supporting **English, Hindi, and all 22 Scheduled Languages of India**.

---

## Technology Stack

- **Frontend:** HTML5, CSS3, Vanilla JavaScript, Responsive Design, Chart.js
- **Backend:** Python 3.12, Flask, REST API Architecture
- **AI / ML:** PyTorch / Torchvision (`MobileNetV2` transfer-learning pipeline for PlantVillage leaf screening) & Scikit-Learn (`DecisionTreeRegressor` for explainable drip allocation estimation)
- **Database & Auth:** Firebase Authentication + Firebase Firestore (with persistent local JSON storage when Firebase credentials are not configured)
- **IoT Hardware:** ESP32 / Arduino (`iot/esp32_sensor.ino`) posting sensor readings to `POST /api/sensor-data`

---

## Project Structure

```text
AgriSmart-AI/
├── frontend/
│   ├── index.html              # Landing page + Farmer Login/Registration modal
│   ├── dashboard.html          # Personalized farmer command dashboard
│   ├── crop-detection.html     # Any-vegetable leaf screening, references, organic fertilizer box & history
│   ├── irrigation.html         # Soil moisture gauge, any-vegetable ESP32 input & water charts
│   ├── weather.html            # All-India State -> Districts weather forecast & crop risk alerts
│   ├── market.html             # Mandi price comparison, trends, produce & buyer forms
│   ├── assistant.html          # Multilingual AI assistant (23 languages) with voice & read-aloud
│   ├── profile.html            # Farm settings & saved history manager (with delete/clear)
│   ├── css/style.css
│   ├── js/
│   └── assets/
├── backend/
│   ├── app.py                  # Flask app factory & static frontend host
│   ├── config.py               # Environment config, vegetable thresholds & 23 language mappings
│   ├── routes/                 # Modular REST API blueprints
│   ├── services/               # DB, Disease ML, Irrigation, Weather, Market, Assistant
│   ├── utils/                  # Input validators & error helpers
│   └── requirements.txt
├── ml_models/
│   ├── disease_detection/      # PyTorch MobileNetV2 model, training script & knowledge JSON
│   └── datasets/               # PlantVillage dataset instructions
├── iot/
│   └── esp32_sensor.ino        # ESP32 soil moisture + DHT22 firmware
├── firestore.rules             # User-scoped Firestore security rules
├── start_agrismart.bat         # Windows one-click launcher
├── .env.example
├── .gitignore
└── README.md
```

---

## Quick Setup & Running Locally

### 1. Create & Activate Virtual Environment

```powershell
cd AgriSmart-AI
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r backend/requirements.txt
```

*(Note: If you do not plan to train or run a `.pth` PyTorch model locally, `torch` and `torchvision` are optional—the app automatically uses its built-in visual leaf screening pipeline.)*

### 2. Configure Environment Variables

Copy `.env.example` to `.env` and fill in any API keys you have:

```powershell
Copy-Item .env.example .env
```

All external keys (`FIREBASE_CREDENTIALS_PATH`, `OPENWEATHER_API_KEY`, `DATA_GOV_API_KEY`, `GEMINI_API_KEY`, `OPENAI_API_KEY`, `DISEASE_MODEL_PATH`) are optional; built-in regional fallbacks and local JSON persistence work out-of-the-box.

### 3. Run the Application

```powershell
.\venv\Scripts\python.exe backend\app.py
```

Or double-click `start_agrismart.bat` on Windows. Then open **http://127.0.0.1:5000** in your browser.

---

## REST API Endpoints Summary

- `POST /api/register` — Register a farmer profile
- `POST /api/login` — Authenticate or launch Quick Farmer Access
- `POST /api/logout` — Clear session
- `GET /api/dashboard` — Personalized dashboard summary
- `POST /api/detect-disease` — Vegetable leaf symptom screening & organic fertilizer guidance (`multipart/form-data`)
- `GET / DELETE /api/disease-history` & `DELETE /api/disease-history/<id>` — View or remove saved leaf scan history
- `POST /api/sensor-data` — Ingest ESP32 soil moisture & temperature JSON
- `GET / DELETE /api/sensor-history` & `DELETE /api/sensor-history/<id>` — View or remove sensor readings
- `GET /api/weather` — Current weather, 5-day forecast & crop risk alerts
- `GET /api/market-prices` — State & district APMC mandi min/max/modal rates & trend
- `GET / POST /api/produce-listings` & `DELETE /api/produce-listings/<id>` — Browse, publish, or delete farmer produce
- `GET / POST /api/buyer-enquiries` — Submit or review buyer enquiries
- `POST /api/assistant` — Ask multilingual farming assistant (`en`, `hi`, and all 22 Scheduled Languages of India)
- `GET / DELETE /api/assistant/history` & `DELETE /api/assistant/history/<id>` — View or clear assistant history
- `GET /api/farmer-profile` / `PUT /api/farmer-profile` — Read or update farmer profile
- `GET /api/docs` — Live JSON API reference

---

## Testing

AgriSmart AI includes an automated **pytest** suite (`tests/`) covering unit logic, Flask REST API routes, mocked external APIs, and frontend HTML/JS integrity — runnable completely offline without API keys.

### Install Test Dependencies

```bash
pip install -r requirements-dev.txt
```

### Run Tests & Coverage

```bash
# Run full test suite
pytest

# Run with line-by-line coverage summary across backend modules
pytest --cov=backend --cov-report=term-missing
```

### What Is Covered

- **Unit Tests ([tests/test_unit_validators_and_services.py](tests/test_unit_validators_and_services.py)):** Input validation (`validate_email`, Indian phone numbers, sanitization, allowed extensions), Pillow leaf image screening (rejecting tiny/blank/blurry/non-leaf uploads, recommending organic & bio-fertilizers), irrigation soil-moisture bands, weather alert thresholds, strict APMC state/district filtering, and offline 23-language assistant fallback.
- **API Route & Integration Tests ([tests/test_api_routes.py](tests/test_api_routes.py)):** Farmer registration/login/profile lifecycle, disease scan upload error handling & history deletion, IoT sensor payload validation & token auth, dashboard empty/populated states, mocked OpenWeatherMap / Agmarknet / Gemini external calls, health check, and 404 handling.
- **Frontend Page & Asset Checks ([tests/test_frontend_ui.py](tests/test_frontend_ui.py)):** All 8 HTML views return `HTTP 200`, zero demo banners, every referenced local stylesheet/script/image/SVG exists on disk, crop inputs have no pre-filled default vegetable, organic fertilizer box & delete controls exist, and `i18n.js` / `india-locations.js` datasets are complete.
- **CI Workflow ([.github/workflows/test.yml](.github/workflows/test.yml)):** Automatically executes `pytest --cov=backend --cov-report=term-missing` on every push and pull request to `main`.

