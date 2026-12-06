"""Dashboard summary, social impact metrics, and API documentation routes."""
from flask import Blueprint, request, session
from backend.services.db_service import db_service
from backend.services.irrigation_service import irrigation_service
from backend.services.market_service import market_service
from backend.services.weather_service import weather_service
from backend.utils.validators import success_response

dashboard_bp = Blueprint("dashboard", __name__, url_prefix="/api")


@dashboard_bp.get("/dashboard")
def get_dashboard():
    farmer_id = request.args.get("farmer_id") or session.get("farmer_id") or "demo_farmer"
    profile = db_service.get_farmer_profile(farmer_id) or {
        "farmer_id": farmer_id,
        "full_name": "Guest Farmer",
        "state": "Maharashtra",
        "district": "Nashik",
        "main_crop": "Tomato",
        "preferred_language": "en",
        "farm_size_acres": 2.0,
        "soil_type": "Loamy",
    }
    crop = profile.get("main_crop", "Tomato")
    district = profile.get("district", "Nashik")
    state = profile.get("state", "Maharashtra")

    sensor_history = db_service.list_records("sensor_readings", farmer_id=farmer_id, limit=14)
    latest_sensor = sensor_history[0] if sensor_history else None
    irrigation_eval = None
    if latest_sensor:
        irrigation_eval = irrigation_service.evaluate_reading(
            soil_moisture=latest_sensor["soil_moisture"],
            temperature=latest_sensor["temperature"],
            crop=crop,
            soil_type=profile.get("soil_type", "Loamy"),
        )
    detections = db_service.list_records("crop_detections", farmer_id=farmer_id, limit=10)
    weather = weather_service.get_weather(district=district, state=state, crop=crop)
    market = market_service.get_market_prices(crop=crop, state=state, district=district)
    impact = db_service.get_impact_statistics()

    healthy_count = sum(1 for d in detections if d.get("is_healthy"))
    diseased_count = len(detections) - healthy_count

    return success_response({
        "farmer_id": farmer_id,
        "profile": profile,
        "weather": weather,
        "irrigation": irrigation_eval,
        "latest_sensor": latest_sensor,
        "sensor_trend": list(reversed(sensor_history)),
        "crop_health_summary": {
            "total_scans": len(detections),
            "healthy_scans": healthy_count,
            "alert_scans": diseased_count,
            "latest_detection": detections[0] if detections else None,
        },
        "market_highlight": {
            "crop": crop,
            "markets": market["markets"][:2],
            "is_demo": market["is_demo"],
            "source_label": market["source_label"],
        },
        "impact": impact,
        "database_mode": "firebase" if db_service.firebase_enabled else "demo",
    })


@dashboard_bp.get("/impact")
def get_impact():
    return success_response({"impact": db_service.get_impact_statistics()})


@dashboard_bp.get("/docs")
def api_docs():
    """Structured REST API documentation endpoint."""
    endpoints = [
        {"method": "POST", "path": "/api/register", "description": "Register a new farmer (Firebase Auth + Firestore or Demo Mode)."},
        {"method": "POST", "path": "/api/login", "description": "Authenticate farmer or launch Demo Farmer login."},
        {"method": "POST", "path": "/api/logout", "description": "Clear active server session."},
        {"method": "GET", "path": "/api/dashboard", "description": "Fetch personalized dashboard summary, charts, weather, alerts, and market highlight."},
        {"method": "POST", "path": "/api/detect-disease", "description": "Analyze uploaded crop leaf photo via PyTorch CNN or Demo Mode."},
        {"method": "GET", "path": "/api/disease-history", "description": "List saved crop disease detection reports."},
        {"method": "POST", "path": "/api/sensor-data", "description": "Ingest ESP32/Arduino soil moisture & temperature JSON payload."},
        {"method": "GET", "path": "/api/sensor-history", "description": "Retrieve historical sensor readings and irrigation evaluation."},
        {"method": "GET", "path": "/api/weather", "description": "Fetch current weather, forecast, and agricultural risk alerts."},
        {"method": "GET", "path": "/api/market-prices", "description": "Fetch mandi min/max/modal prices and historical trends."},
        {"method": "POST", "path": "/api/produce-listings", "description": "Register farmer produce for buyer discovery."},
        {"method": "POST", "path": "/api/buyer-enquiries", "description": "Submit a buyer enquiry for listed produce."},
        {"method": "POST", "path": "/api/assistant", "description": "Ask the multilingual AI farming assistant (EN/HI/MR)."},
        {"method": "GET", "path": "/api/farmer-profile", "description": "Read farmer profile details."},
        {"method": "PUT", "path": "/api/farmer-profile", "description": "Update farmer profile, language, crop, or location."},
    ]
    return success_response({"service": "AgriSmart AI REST API", "version": "1.0.0", "endpoints": endpoints})
