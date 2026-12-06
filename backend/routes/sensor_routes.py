"""IoT sensor ingestion and smart irrigation REST API routes."""
from flask import Blueprint, request, session
from backend.config import Config
from backend.services.db_service import db_service
from backend.services.irrigation_service import irrigation_service
from backend.utils.validators import error_response, success_response, validate_required_fields

sensor_bp = Blueprint("sensor", __name__, url_prefix="/api")


@sensor_bp.post("/sensor-data")
def ingest_sensor_data():
    if Config.IOT_DEVICE_API_KEY:
        provided_key = request.headers.get("X-Device-Key", "")
        if provided_key != Config.IOT_DEVICE_API_KEY and not request.json.get("is_demo"):
            return error_response("Unauthorized IoT device API key.", 401)

    data = request.get_json(silent=True)
    ok, err = validate_required_fields(data, ["soil_moisture", "temperature"])
    if not ok:
        return error_response(err, 400)

    try:
        moisture = float(data["soil_moisture"])
        temperature = float(data["temperature"])
        humidity = float(data.get("humidity", 60.0))
    except (TypeError, ValueError):
        return error_response("soil_moisture and temperature must be numeric.", 400)

    if not (0 <= moisture <= 100):
        return error_response("soil_moisture must be between 0 and 100%.", 400)
    if not (-10 <= temperature <= 65):
        return error_response("temperature must be between -10 and 65°C.", 400)

    farmer_id = data.get("farmer_id") or session.get("farmer_id") or "demo_farmer"
    profile = db_service.get_farmer_profile(farmer_id) or {}
    crop = data.get("crop") or profile.get("main_crop") or "Tomato"
    soil_type = data.get("soil_type") or profile.get("soil_type") or "Loamy"
    is_demo = bool(data.get("is_demo", False))
    source = "simulated_demo" if is_demo else str(data.get("source", "esp32_iot"))

    evaluation = irrigation_service.evaluate_reading(
        soil_moisture=moisture,
        temperature=temperature,
        crop=crop,
        soil_type=soil_type,
        humidity=humidity,
    )

    saved = db_service.add_record(
        "sensor_readings",
        {
            "farmer_id": farmer_id,
            "crop": crop,
            "soil_moisture": evaluation["soil_moisture"],
            "temperature": evaluation["temperature"],
            "humidity": evaluation["humidity"],
            "soil_condition": evaluation["soil_condition"],
            "water_liters_estimated": evaluation["estimated_water_liters_per_acre"],
            "source": source,
            "is_demo": is_demo,
        },
    )
    return success_response({"reading": saved, "evaluation": evaluation}, 201)


@sensor_bp.get("/sensor-history")
def get_sensor_history():
    farmer_id = request.args.get("farmer_id") or session.get("farmer_id") or "demo_farmer"
    profile = db_service.get_farmer_profile(farmer_id) or {}
    readings = db_service.list_records("sensor_readings", farmer_id=farmer_id, limit=30)

    # Oldest to newest for charts
    chronological = list(reversed(readings))
    latest = readings[0] if readings else None
    evaluation = None
    if latest:
        evaluation = irrigation_service.evaluate_reading(
            soil_moisture=latest["soil_moisture"],
            temperature=latest["temperature"],
            crop=latest.get("crop") or profile.get("main_crop", "Tomato"),
            soil_type=profile.get("soil_type", "Loamy"),
            humidity=latest.get("humidity", 60.0),
        )

    return success_response({
        "farmer_id": farmer_id,
        "latest": latest,
        "evaluation": evaluation,
        "history": chronological,
        "thresholds": Config.CROP_THRESHOLDS,
    })


@sensor_bp.delete("/sensor-history/<record_id>")
def delete_sensor_record(record_id: str):
    farmer_id = request.args.get("farmer_id") or session.get("farmer_id") or "demo_farmer"
    deleted = db_service.delete_record("sensor_readings", record_id, farmer_id=farmer_id)
    if not deleted:
        return error_response("Sensor reading not found.", 404)
    return success_response({"message": "Sensor reading deleted.", "deleted_id": record_id})


@sensor_bp.delete("/sensor-history")
def clear_sensor_history():
    farmer_id = request.args.get("farmer_id") or session.get("farmer_id") or "demo_farmer"
    count = db_service.clear_records("sensor_readings", farmer_id=farmer_id)
    return success_response({"message": f"Cleared {count} sensor reading(s).", "deleted_count": count})
