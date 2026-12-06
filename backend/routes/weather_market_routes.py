"""Weather monitoring, mandi market prices, produce listings, and buyer enquiries."""
from flask import Blueprint, request, session
from backend.services.db_service import db_service
from backend.services.market_service import market_service
from backend.services.weather_service import weather_service
from backend.utils.validators import error_response, sanitize_text, success_response, validate_required_fields

weather_market_bp = Blueprint("weather_market", __name__, url_prefix="/api")


@weather_market_bp.get("/weather")
def get_weather():
    farmer_id = request.args.get("farmer_id") or session.get("farmer_id") or "demo_farmer"
    profile = db_service.get_farmer_profile(farmer_id) or {}
    district = sanitize_text(request.args.get("district") or profile.get("district") or "Nashik", 60)
    state = sanitize_text(request.args.get("state") or profile.get("state") or "Maharashtra", 60)
    crop = sanitize_text(request.args.get("crop") or profile.get("main_crop") or "Tomato", 40)

    weather = weather_service.get_weather(district=district, state=state, crop=crop)
    return success_response({"weather": weather})


@weather_market_bp.get("/market-prices")
def get_market_prices():
    crop = sanitize_text(request.args.get("crop") or "Tomato", 40)
    state = sanitize_text(request.args.get("state") or "", 60)
    district = sanitize_text(request.args.get("district") or "", 60)
    market_data = market_service.get_market_prices(crop=crop, state=state, district=district)
    return success_response({"market_data": market_data})


@weather_market_bp.get("/produce-listings")
def list_produce():
    listings = db_service.list_records("produce_listings", limit=30)
    return success_response({"listings": listings})


@weather_market_bp.post("/produce-listings")
def create_produce_listing():
    data = request.get_json(silent=True)
    ok, err = validate_required_fields(
        data, ["crop", "quantity_quintals", "expected_price_per_quintal", "state", "district"]
    )
    if not ok:
        return error_response(err, 400)

    try:
        qty = float(data["quantity_quintals"])
        price = float(data["expected_price_per_quintal"])
        if qty <= 0 or price <= 0:
            return error_response("Quantity and expected price must be positive numbers.", 400)
    except (TypeError, ValueError):
        return error_response("Quantity and price must be numeric.", 400)

    farmer_id = data.get("farmer_id") or session.get("farmer_id") or "demo_farmer"
    profile = db_service.get_farmer_profile(farmer_id) or {}

    record = db_service.add_record(
        "produce_listings",
        {
            "farmer_id": farmer_id,
            "farmer_name": profile.get("full_name", data.get("farmer_name", "Farmer")),
            "crop": sanitize_text(data["crop"], 40),
            "variety": sanitize_text(data.get("variety", "Standard"), 60) or "Standard",
            "quantity_quintals": round(qty, 2),
            "expected_price_per_quintal": round(price, 2),
            "state": sanitize_text(data["state"], 60),
            "district": sanitize_text(data["district"], 60),
            "harvest_date": sanitize_text(data.get("harvest_date", "Ready Now"), 30),
            "organic_certified": bool(data.get("organic_certified", False)),
            "status": "Available",
            "is_demo": not db_service.firebase_enabled,
        },
    )
    return success_response({"message": "Produce listing created.", "listing": record}, 201)


@weather_market_bp.post("/buyer-enquiries")
def create_buyer_enquiry():
    data = request.get_json(silent=True)
    ok, err = validate_required_fields(
        data, ["buyer_name", "buyer_contact", "crop", "required_quantity_quintals"]
    )
    if not ok:
        return error_response(err, 400)

    try:
        req_qty = float(data["required_quantity_quintals"])
        if req_qty <= 0:
            return error_response("Required quantity must be greater than zero.", 400)
    except (TypeError, ValueError):
        return error_response("Required quantity must be numeric.", 400)

    record = db_service.add_record(
        "buyer_enquiries",
        {
            "listing_id": sanitize_text(data.get("listing_id", ""), 60),
            "farmer_id": sanitize_text(data.get("farmer_id", "demo_farmer"), 60),
            "buyer_name": sanitize_text(data["buyer_name"], 100),
            "buyer_contact": sanitize_text(data["buyer_contact"], 80),
            "crop": sanitize_text(data["crop"], 40),
            "required_quantity_quintals": round(req_qty, 2),
            "offered_price_per_quintal": data.get("offered_price_per_quintal"),
            "notes": sanitize_text(data.get("notes", ""), 300),
        },
    )
    return success_response({"message": "Buyer enquiry submitted successfully.", "enquiry": record}, 201)


@weather_market_bp.get("/buyer-enquiries")
def list_buyer_enquiries():
    farmer_id = request.args.get("farmer_id") or session.get("farmer_id") or "demo_farmer"
    enquiries = db_service.list_records("buyer_enquiries", farmer_id=farmer_id, limit=25)
    return success_response({"enquiries": enquiries})


@weather_market_bp.delete("/produce-listings/<record_id>")
def delete_produce_listing(record_id: str):
    farmer_id = request.args.get("farmer_id") or session.get("farmer_id") or "demo_farmer"
    deleted = db_service.delete_record("produce_listings", record_id, farmer_id=farmer_id)
    if not deleted:
        return error_response("Produce listing not found or unauthorized.", 404)
    return success_response({"message": "Produce listing deleted.", "deleted_id": record_id})
