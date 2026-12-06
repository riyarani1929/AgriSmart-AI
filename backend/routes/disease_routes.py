"""Crop disease detection and detection history routes."""
import tempfile
import uuid
from pathlib import Path
from flask import Blueprint, request, session
from werkzeug.utils import secure_filename

from backend.config import Config
from backend.services.db_service import db_service
from backend.services.disease_service import disease_service
from backend.utils.validators import allowed_image_file, error_response, success_response

disease_bp = Blueprint("disease", __name__, url_prefix="/api")


@disease_bp.post("/detect-disease")
def detect_disease():
    crop_type = request.form.get("crop_type", "Tomato").strip()
    farmer_id = request.form.get("farmer_id") or session.get("farmer_id") or "demo_farmer"
    sample_name = request.form.get("sample_image", "").strip()

    upload_dir = Config.UPLOAD_FOLDER
    try:
        upload_dir.mkdir(parents=True, exist_ok=True)
    except OSError:
        upload_dir = Path(tempfile.gettempdir()) / "agrismart_runtime" / "uploads"
        upload_dir.mkdir(parents=True, exist_ok=True)
    saved_path = None
    cleanup_needed = False

    if "image" in request.files and request.files["image"].filename:
        file = request.files["image"]
        if not allowed_image_file(file.filename, Config.ALLOWED_IMAGE_EXTENSIONS):
            return error_response(
                "Unsupported file format. Please upload PNG, JPG, JPEG, or WEBP crop leaf images.",
                400,
            )
        safe_name = secure_filename(file.filename)
        saved_path = upload_dir / f"{uuid.uuid4().hex[:8]}_{safe_name}"
        file.save(saved_path)
        cleanup_needed = True
        display_image_name = safe_name
    elif sample_name:
        # Allow testing curated local sample images directly from Demo Mode UI
        safe_sample = Path(sample_name).name
        candidate = Config.FRONTEND_DIR / "assets" / "samples" / safe_sample
        if not candidate.exists():
            return error_response("Selected sample image was not found.", 404)
        saved_path = candidate
        display_image_name = safe_sample
    else:
        return error_response("Please upload a crop leaf photograph or select a sample leaf image.", 400)

    try:
        analysis = disease_service.analyze_leaf(saved_path, crop_type, display_image_name)
        record = db_service.add_record(
            "crop_detections",
            {
                "farmer_id": farmer_id,
                "crop_type": analysis["crop_type"],
                "prediction": analysis["prediction"],
                "is_healthy": analysis["is_healthy"],
                "confidence": analysis["confidence"],
                "mode": analysis["mode"],
                "image_name": display_image_name,
                "symptoms": analysis["symptoms"],
                "recommendations": analysis["recommendations"],
            },
        )
        return success_response({"result": analysis, "record": record})
    except ValueError as exc:
        return error_response(str(exc), 400)
    finally:
        if cleanup_needed and saved_path and saved_path.exists():
            try:
                saved_path.unlink()
            except OSError:
                pass


@disease_bp.get("/disease-history")
def disease_history():
    farmer_id = request.args.get("farmer_id") or session.get("farmer_id") or "demo_farmer"
    records = db_service.list_records("crop_detections", farmer_id=farmer_id, limit=25)
    return success_response({"history": records, "farmer_id": farmer_id})


@disease_bp.delete("/disease-history/<record_id>")
def delete_disease_record(record_id: str):
    farmer_id = request.args.get("farmer_id") or session.get("farmer_id") or "demo_farmer"
    deleted = db_service.delete_record("crop_detections", record_id, farmer_id=farmer_id)
    if not deleted:
        return error_response("Crop disease report not found.", 404)
    return success_response({"message": "Crop disease report deleted.", "deleted_id": record_id})


@disease_bp.delete("/disease-history")
def clear_disease_history():
    farmer_id = request.args.get("farmer_id") or session.get("farmer_id") or "demo_farmer"
    count = db_service.clear_records("crop_detections", farmer_id=farmer_id)
    return success_response({"message": f"Cleared {count} crop disease report(s).", "deleted_count": count})
