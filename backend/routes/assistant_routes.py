"""AI Farming Assistant REST API routes."""
from flask import Blueprint, request, session
from backend.services.assistant_service import assistant_service
from backend.services.db_service import db_service
from backend.utils.validators import error_response, sanitize_text, success_response, validate_required_fields

assistant_bp = Blueprint("assistant", __name__, url_prefix="/api")


@assistant_bp.post("/assistant")
def ask_assistant():
    data = request.get_json(silent=True)
    ok, err = validate_required_fields(data, ["question"])
    if not ok:
        return error_response(err, 400)

    farmer_id = data.get("farmer_id") or session.get("farmer_id") or "demo_farmer"
    profile = db_service.get_farmer_profile(farmer_id) or {}
    language = data.get("language") or profile.get("preferred_language") or "en"
    question = sanitize_text(data["question"], 800)

    reply = assistant_service.ask(question=question, language=language, context=profile)
    saved = db_service.add_record(
        "chatbot_history",
        {
            "farmer_id": farmer_id,
            "language": reply["language"],
            "question": question,
            "answer": reply["answer"],
            "mode": reply["mode"],
        },
    )
    return success_response({"reply": reply, "record": saved})


@assistant_bp.get("/assistant/history")
def assistant_history():
    farmer_id = request.args.get("farmer_id") or session.get("farmer_id") or "demo_farmer"
    history = db_service.list_records("chatbot_history", farmer_id=farmer_id, limit=30)
    return success_response({"history": list(reversed(history)), "farmer_id": farmer_id})


@assistant_bp.delete("/assistant/history/<record_id>")
def delete_assistant_record(record_id: str):
    farmer_id = request.args.get("farmer_id") or session.get("farmer_id") or "demo_farmer"
    deleted = db_service.delete_record("chatbot_history", record_id, farmer_id=farmer_id)
    if not deleted:
        return error_response("Conversation entry not found.", 404)
    return success_response({"message": "Conversation entry deleted.", "deleted_id": record_id})


@assistant_bp.delete("/assistant/history")
def clear_assistant_history():
    farmer_id = request.args.get("farmer_id") or session.get("farmer_id") or "demo_farmer"
    count = db_service.clear_records("chatbot_history", farmer_id=farmer_id)
    return success_response({"message": f"Cleared {count} conversation(s).", "deleted_count": count})
