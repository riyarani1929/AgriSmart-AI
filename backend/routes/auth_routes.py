"""Authentication and farmer profile REST API routes."""
from flask import Blueprint, request, session
from backend.config import Config
from backend.services.db_service import db_service
from backend.utils.validators import (
    error_response,
    sanitize_text,
    success_response,
    validate_email,
    validate_phone,
    validate_required_fields,
)

auth_bp = Blueprint("auth", __name__, url_prefix="/api")


@auth_bp.get("/config/public")
def public_config():
    """Return safe, public frontend configuration (never private API keys)."""
    fb_cfg = Config.FIREBASE_WEB_CONFIG
    firebase_web_ready = bool(fb_cfg.get("apiKey") and fb_cfg.get("projectId"))
    return success_response({
        "firebase_web_enabled": firebase_web_ready and db_service.firebase_enabled,
        "firebase_config": fb_cfg if firebase_web_ready else None,
        "database_mode": "firebase" if db_service.firebase_enabled else "demo",
        "supported_languages": sorted(list(Config.SUPPORTED_LANGUAGES)),
    })


@auth_bp.post("/register")
def register():
    data = request.get_json(silent=True)
    ok, err = validate_required_fields(
        data, ["full_name", "mobile", "email", "password", "state", "district"]
    )
    if not ok:
        return error_response(err, 400)

    if not validate_email(data["email"]):
        return error_response("Please enter a valid email address.", 400)
    if not validate_phone(data["mobile"]):
        return error_response("Please enter a valid 10-digit Indian mobile number.", 400)
    if len(str(data["password"])) < 6:
        return error_response("Password must be at least 6 characters long.", 400)

    try:
        farm_size = float(data.get("farm_size_acres", 2.0))
        if farm_size <= 0 or farm_size > 10000:
            return error_response("Farm size must be between 0.1 and 10,000 acres.", 400)
    except (TypeError, ValueError):
        return error_response("Farm size must be a valid number.", 400)

    lang = data.get("preferred_language", "en")
    if lang not in Config.ASSISTANT_LANGUAGES:
        lang = "en"

    clean_payload = {
        "full_name": sanitize_text(data["full_name"], 100),
        "mobile": sanitize_text(data["mobile"], 15),
        "email": sanitize_text(data["email"], 120),
        "password": str(data["password"]),
        "state": sanitize_text(data["state"], 60),
        "district": sanitize_text(data["district"], 60),
        "preferred_language": lang,
        "farm_size_acres": farm_size,
        "main_crop": sanitize_text(data.get("main_crop", "Tomato"), 40) or "Tomato",
        "soil_type": sanitize_text(data.get("soil_type", "Loamy"), 40) or "Loamy",
        "irrigation_method": sanitize_text(data.get("irrigation_method", "Drip Irrigation"), 50) or "Drip Irrigation",
    }

    try:
        result = db_service.register_farmer(clean_payload)
        session["farmer_id"] = result["uid"]
        return success_response(
            {
                "message": "Farmer registered successfully.",
                "farmer_id": result["uid"],
                "profile": result["profile"],
                "mode": result["mode"],
            },
            201,
        )
    except ValueError as exc:
        return error_response(str(exc), 409)


@auth_bp.post("/login")
def login():
    data = request.get_json(silent=True) or {}
    if data.get("demo_login"):
        uid = "demo_farmer"
        profile = db_service.get_farmer_profile(uid)
        session["farmer_id"] = uid
        return success_response({
            "message": "Logged into Demo Farmer account.",
            "farmer_id": uid,
            "profile": profile,
            "mode": "demo",
        })

    firebase_id_token = data.get("firebase_id_token")
    if firebase_id_token:
        try:
            result = db_service.login_farmer("", "", firebase_id_token=firebase_id_token)
            session["farmer_id"] = result["uid"]
            return success_response({
                "message": "Login successful.",
                "farmer_id": result["uid"],
                "profile": result["profile"],
                "mode": result["mode"],
            })
        except ValueError as exc:
            return error_response(str(exc), 401)

    ok, err = validate_required_fields(data, ["email", "password"])
    if not ok:
        return error_response(err, 400)

    try:
        result = db_service.login_farmer(data["email"], data["password"])
        session["farmer_id"] = result["uid"]
        return success_response({
            "message": "Login successful.",
            "farmer_id": result["uid"],
            "profile": result["profile"],
            "mode": result["mode"],
        })
    except ValueError as exc:
        return error_response(str(exc), 401)


@auth_bp.post("/logout")
def logout():
    session.pop("farmer_id", None)
    return success_response({"message": "Logged out successfully."})


@auth_bp.get("/farmer-profile")
def get_profile():
    farmer_id = request.args.get("farmer_id") or session.get("farmer_id") or "demo_farmer"
    profile = db_service.get_farmer_profile(farmer_id)
    if not profile:
        return error_response("Farmer profile not found.", 404)
    return success_response({
        "farmer_id": farmer_id,
        "profile": profile,
        "database_mode": "firebase" if db_service.firebase_enabled else "demo",
    })


@auth_bp.put("/farmer-profile")
def update_profile():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return error_response("Invalid JSON body.", 400)

    farmer_id = data.get("farmer_id") or session.get("farmer_id") or "demo_farmer"
    if "mobile" in data and data["mobile"] and not validate_phone(data["mobile"]):
        return error_response("Mobile number must be 10 digits.", 400)
    if "preferred_language" in data and data["preferred_language"] not in Config.ASSISTANT_LANGUAGES:
        return error_response("Unsupported preferred language code.", 400)

    updated = db_service.update_farmer_profile(farmer_id, data)
    return success_response({
        "message": "Profile updated successfully.",
        "farmer_id": farmer_id,
        "profile": updated,
    })
