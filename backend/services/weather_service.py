"""Weather monitoring and crop risk advisory service."""
from datetime import datetime, timedelta
from typing import Any, Dict, List
import requests

from backend.config import Config


SAMPLE_WEATHER_BY_DISTRICT = {
    "Nashik": {"temp": 29.4, "humidity": 76, "rain_prob": 62, "wind_kmh": 14.2, "condition": "Scattered Clouds & Morning Dew"},
    "Pune": {"temp": 28.1, "humidity": 68, "rain_prob": 40, "wind_kmh": 12.5, "condition": "Partly Cloudy"},
    "Nagpur": {"temp": 36.8, "humidity": 38, "rain_prob": 12, "wind_kmh": 16.0, "condition": "Hot & Dry"},
    "Ludhiana": {"temp": 33.2, "humidity": 52, "rain_prob": 20, "wind_kmh": 11.8, "condition": "Clear & Sunny"},
    "Indore": {"temp": 31.0, "humidity": 58, "rain_prob": 35, "wind_kmh": 13.0, "condition": "Warm Breeze"},
    "Bengaluru Urban": {"temp": 26.5, "humidity": 72, "rain_prob": 55, "wind_kmh": 15.4, "condition": "Light Showers Expected"},
    "Bengaluru Rural": {"temp": 26.8, "humidity": 70, "rain_prob": 52, "wind_kmh": 14.8, "condition": "Light Showers Expected"},
    "Varanasi": {"temp": 34.5, "humidity": 64, "rain_prob": 30, "wind_kmh": 10.2, "condition": "Warm & Humid"},
}

STATE_CLIMATE_BASELINES = {
    "maharashtra": (30.5, 64, 42, 13.5),
    "punjab": (31.8, 52, 24, 11.5),
    "haryana": (32.4, 50, 22, 12.0),
    "uttar pradesh": (33.0, 62, 32, 10.8),
    "madhya pradesh": (32.2, 54, 30, 12.4),
    "rajasthan": (36.5, 36, 14, 15.5),
    "gujarat": (34.0, 52, 26, 15.0),
    "karnataka": (28.0, 68, 48, 14.2),
    "kerala": (29.2, 82, 72, 13.8),
    "tamil nadu": (31.5, 70, 44, 14.5),
    "andhra pradesh": (32.8, 68, 42, 14.0),
    "telangana": (32.4, 58, 36, 12.8),
    "west bengal": (31.0, 78, 58, 11.8),
    "bihar": (32.5, 68, 38, 10.5),
    "odisha": (31.4, 76, 56, 13.6),
    "assam": (28.4, 82, 68, 9.8),
    "himachal pradesh": (21.5, 62, 46, 10.2),
    "uttarakhand": (24.0, 64, 48, 10.6),
    "jammu and kashmir": (20.2, 58, 40, 11.0),
    "ladakh": (14.5, 34, 12, 14.0),
}


class WeatherService:
    """Provides OpenWeatherMap data if configured, or clearly labelled sample weather data."""

    def _build_alerts_and_advisories(
        self, temp: float, humidity: float, rain_prob: float, wind_kmh: float, crop: str
    ) -> Dict[str, Any]:
        alerts: List[Dict[str, str]] = []
        advisories: List[str] = []

        if rain_prob >= 65:
            alerts.append({
                "type": "heavy_rainfall",
                "severity": "high",
                "title": "Heavy Rainfall Alert",
                "message": f"High rain probability ({rain_prob}%). Delay fertilizer/spray applications and clear field drainage channels.",
            })
            advisories.append("Avoid spraying foliar nutrients or crop protection inputs before expected rainfall.")
        elif rain_prob <= 15 and humidity < 45:
            alerts.append({
                "type": "low_rainfall",
                "severity": "moderate",
                "title": "Low Rainfall & Dry Air Warning",
                "message": "Dry weather increases soil moisture loss. Prioritize mulching and morning drip irrigation.",
            })
            advisories.append("Conserve soil moisture with straw or organic mulching around crop root zones.")

        if temp >= 35.0:
            alerts.append({
                "type": "high_temperature",
                "severity": "high",
                "title": "High Temperature / Heat Stress Alert",
                "message": f"Temperature at {temp}°C may cause flower drop or leaf wilt in {crop}. Irrigate during cooler hours.",
            })
            advisories.append("Schedule irrigation before 8:00 AM or after 5:30 PM to minimize evaporation.")

        if humidity >= 75 and 18 <= temp <= 32:
            alerts.append({
                "type": "disease_risk",
                "severity": "moderate",
                "title": "Crop Fungal Disease Risk",
                "message": f"Warm humid air ({humidity}% RH) favors Early/Late Blight and fungal leaf spots in {crop}.",
            })
            advisories.append("Scout lower leaves closely for dark spots and keep plant canopy well-ventilated.")

        if wind_kmh >= 22:
            alerts.append({
                "type": "high_wind",
                "severity": "moderate",
                "title": "High Wind Advisory",
                "message": f"Wind speed ({wind_kmh} km/h) can cause spray drift and lodging in tall crops like Maize.",
            })

        if not alerts:
            alerts.append({
                "type": "normal",
                "severity": "low",
                "title": "Favorable Farming Conditions",
                "message": "Weather parameters are currently within moderate ranges for field operations.",
            })
            advisories.append("Good window for routine weeding, scouting, and scheduled soil checks.")

        return {"alerts": alerts, "advisories": advisories}

    def get_weather(self, district: str = "Nashik", state: str = "Maharashtra", crop: str = "Tomato") -> Dict[str, Any]:
        api_key = Config.OPENWEATHER_API_KEY
        if api_key:
            try:
                query = f"{district},{state},IN"
                resp = requests.get(
                    "https://api.openweathermap.org/data/2.5/weather",
                    params={"q": query, "appid": api_key, "units": "metric"},
                    timeout=8,
                )
                if resp.status_code == 200:
                    data = resp.json()
                    temp = round(float(data["main"]["temp"]), 1)
                    humidity = int(data["main"]["humidity"])
                    wind_kmh = round(float(data["wind"].get("speed", 0)) * 3.6, 1)
                    condition = data["weather"][0]["description"].title() if data.get("weather") else "Clear"
                    rain_prob = 75 if "rain" in condition.lower() else (45 if humidity > 75 else 15)

                    forecast_resp = requests.get(
                        "https://api.openweathermap.org/data/2.5/forecast",
                        params={"q": query, "appid": api_key, "units": "metric"},
                        timeout=8,
                    )
                    forecast = []
                    if forecast_resp.status_code == 200:
                        seen_dates = set()
                        for entry in forecast_resp.json().get("list", []):
                            date_str = entry["dt_txt"].split(" ")[0]
                            if date_str not in seen_dates:
                                seen_dates.add(date_str)
                                forecast.append({
                                    "date": date_str,
                                    "temp_c": round(float(entry["main"]["temp"]), 1),
                                    "humidity": int(entry["main"]["humidity"]),
                                    "rain_prob": int(round(entry.get("pop", 0) * 100)),
                                    "condition": entry["weather"][0]["main"],
                                })
                            if len(forecast) >= 5:
                                break

                    risk = self._build_alerts_and_advisories(temp, humidity, rain_prob, wind_kmh, crop)
                    return {
                        "location": f"{district}, {state}",
                        "current": {
                            "temperature_c": temp,
                            "humidity": humidity,
                            "rainfall_probability": rain_prob,
                            "wind_speed_kmh": wind_kmh,
                            "condition": condition,
                        },
                        "forecast": forecast,
                        "alerts": risk["alerts"],
                        "advisories": risk["advisories"],
                        "is_demo": False,
                        "source_label": "Live OpenWeatherMap API",
                    }
            except Exception as exc:
                print(f"[Weather] Live OpenWeather fetch failed, using sample data: {exc}")

        # Regional fallback using district presets or state climate baseline + deterministic district offset
        if district in SAMPLE_WEATHER_BY_DISTRICT:
            base = SAMPLE_WEATHER_BY_DISTRICT[district]
        else:
            st_temp, st_hum, st_rain, st_wind = STATE_CLIMATE_BASELINES.get(
                state.strip().lower(), (30.2, 65, 42, 13.4)
            )
            seed = sum(ord(ch) for ch in district.lower())
            temp = round(st_temp + ((seed % 7) - 3) * 0.6, 1)
            hum = max(28, min(92, st_hum + ((seed % 9) - 4) * 2))
            rain = max(8, min(90, st_rain + ((seed % 11) - 5) * 3))
            wind = round(st_wind + ((seed % 5) - 2) * 0.9, 1)
            cond = "Showers Likely" if rain >= 60 else ("Hot & Dry" if temp >= 35 and hum < 48 else ("Warm & Humid" if hum >= 74 else "Partly Cloudy"))
            base = {"temp": temp, "humidity": hum, "rain_prob": rain, "wind_kmh": wind, "condition": cond}
        today = datetime.now()
        forecast = []
        deltas = [(0, 0, 0), (1.1, -4, -10), (-1.4, 8, 20), (-2.0, 12, 25), (0.8, -5, -15)]
        for i, (dt, dh, dr) in enumerate(deltas):
            day = today + timedelta(days=i)
            r_prob = max(5, min(95, base["rain_prob"] + dr))
            forecast.append({
                "date": day.strftime("%a, %d %b"),
                "temp_c": round(base["temp"] + dt, 1),
                "humidity": max(25, min(95, base["humidity"] + dh)),
                "rain_prob": r_prob,
                "condition": "Showers Likely" if r_prob >= 60 else ("Partly Cloudy" if r_prob >= 30 else "Sunny"),
            })

        risk = self._build_alerts_and_advisories(
            base["temp"], base["humidity"], base["rain_prob"], base["wind_kmh"], crop
        )
        return {
            "location": f"{district}, {state}",
            "current": {
                "temperature_c": base["temp"],
                "humidity": base["humidity"],
                "rainfall_probability": base["rain_prob"],
                "wind_speed_kmh": base["wind_kmh"],
                "condition": base["condition"],
            },
            "forecast": forecast,
            "alerts": risk["alerts"],
            "advisories": risk["advisories"],
            "is_demo": True,
            "source_label": "SAMPLE WEATHER DATA (Configure OPENWEATHER_API_KEY in .env for live forecasts)",
        }


weather_service = WeatherService()
