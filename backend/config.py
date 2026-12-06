"""Centralized configuration for AgriSmart AI Flask backend."""
import os
import tempfile
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")


class Config:
    """Application configuration loaded securely from environment variables."""

    SECRET_KEY = os.getenv("SECRET_KEY", "agrismart-dev-secret-change-in-prod")
    PORT = int(os.getenv("PORT", "5000"))
    DEBUG = os.getenv("FLASK_DEBUG", "false").lower() == "true"

    IS_SERVERLESS = bool(os.getenv("VERCEL") or os.getenv("AWS_LAMBDA_FUNCTION_NAME"))

    # Paths (serverless / read-only hosts store ephemeral files in /tmp)
    BASE_DIR = BASE_DIR
    BACKEND_DIR = Path(__file__).resolve().parent
    FRONTEND_DIR = BASE_DIR / "frontend"
    _RUNTIME_ROOT = (
        Path(tempfile.gettempdir()) / "agrismart_runtime"
        if IS_SERVERLESS
        else BACKEND_DIR
    )
    UPLOAD_FOLDER = _RUNTIME_ROOT / "uploads"
    DATA_DIR = _RUNTIME_ROOT / "data"
    ML_DIR = BASE_DIR / "ml_models" / "disease_detection"

    MAX_CONTENT_LENGTH = 8 * 1024 * 1024  # 8 MB upload cap
    ALLOWED_IMAGE_EXTENSIONS = {"png", "jpg", "jpeg", "webp"}

    # Firebase Admin & Public Web Config
    FIREBASE_CREDENTIALS_PATH = os.getenv("FIREBASE_CREDENTIALS_PATH", "").strip()
    FIREBASE_CREDENTIALS_JSON = os.getenv("FIREBASE_CREDENTIALS_JSON", "").strip()
    FIREBASE_PROJECT_ID = os.getenv("FIREBASE_PROJECT_ID", "").strip()
    FIREBASE_CLIENT_EMAIL = os.getenv("FIREBASE_CLIENT_EMAIL", "").strip()
    FIREBASE_PRIVATE_KEY = os.getenv("FIREBASE_PRIVATE_KEY", "").strip()
    FIREBASE_WEB_CONFIG = {
        "apiKey": os.getenv("FIREBASE_API_KEY", "").strip(),
        "authDomain": os.getenv("FIREBASE_AUTH_DOMAIN", "").strip(),
        "projectId": os.getenv("FIREBASE_PROJECT_ID", "").strip(),
        "storageBucket": os.getenv("FIREBASE_STORAGE_BUCKET", "").strip(),
        "messagingSenderId": os.getenv("FIREBASE_MESSAGING_SENDER_ID", "").strip(),
        "appId": os.getenv("FIREBASE_APP_ID", "").strip(),
    }

    # External APIs (never exposed to frontend)
    OPENWEATHER_API_KEY = os.getenv("OPENWEATHER_API_KEY", "").strip()
    DATA_GOV_API_KEY = os.getenv("DATA_GOV_API_KEY", "").strip()
    DATA_GOV_RESOURCE_ID = os.getenv(
        "DATA_GOV_RESOURCE_ID", "9ef84268-d588-465a-a308-a864a43d0070"
    ).strip()
    GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip()
    GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash").strip()
    OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "").strip()
    OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini").strip()

    # ML Disease Model Config
    DISEASE_MODEL_PATH = os.getenv("DISEASE_MODEL_PATH", "").strip()
    DISEASE_MODEL_FRAMEWORK = os.getenv("DISEASE_MODEL_FRAMEWORK", "pytorch").strip().lower()

    # IoT Security
    IOT_DEVICE_API_KEY = os.getenv("IOT_DEVICE_API_KEY", "").strip()

    # Configurable Crop & Vegetable Moisture Thresholds (%)
    CROP_THRESHOLDS = {
        "Tomato": {"min_optimal": 45, "max_optimal": 70, "critical_low": 30},
        "Potato": {"min_optimal": 50, "max_optimal": 75, "critical_low": 35},
        "Brinjal": {"min_optimal": 45, "max_optimal": 70, "critical_low": 30},
        "Okra": {"min_optimal": 42, "max_optimal": 68, "critical_low": 28},
        "Chilli": {"min_optimal": 45, "max_optimal": 68, "critical_low": 30},
        "Capsicum": {"min_optimal": 48, "max_optimal": 72, "critical_low": 32},
        "Spinach": {"min_optimal": 50, "max_optimal": 75, "critical_low": 35},
        "Cabbage": {"min_optimal": 50, "max_optimal": 75, "critical_low": 35},
        "Cauliflower": {"min_optimal": 50, "max_optimal": 75, "critical_low": 35},
        "Cucumber": {"min_optimal": 50, "max_optimal": 75, "critical_low": 34},
        "Bitter Gourd": {"min_optimal": 45, "max_optimal": 70, "critical_low": 30},
        "Bottle Gourd": {"min_optimal": 45, "max_optimal": 70, "critical_low": 30},
        "Peas": {"min_optimal": 42, "max_optimal": 68, "critical_low": 28},
        "French Beans": {"min_optimal": 45, "max_optimal": 70, "critical_low": 30},
        "Maize": {"min_optimal": 40, "max_optimal": 65, "critical_low": 28},
        "Rice": {"min_optimal": 65, "max_optimal": 90, "critical_low": 50},
        "Wheat": {"min_optimal": 38, "max_optimal": 62, "critical_low": 25},
        "Cotton": {"min_optimal": 35, "max_optimal": 60, "critical_low": 22},
        "Soybean": {"min_optimal": 42, "max_optimal": 68, "critical_low": 28},
        "Onion": {"min_optimal": 45, "max_optimal": 68, "critical_low": 30},
    }

    SUPPORTED_LANGUAGES = {"en", "hi", "mr"}

    # English, Hindi, followed by all 22 Scheduled Languages of India (for AI Assistant)
    ASSISTANT_LANGUAGES = {
        "en": "English",
        "hi": "Hindi",
        "as": "Assamese",
        "bn": "Bengali",
        "brx": "Bodo",
        "doi": "Dogri",
        "gu": "Gujarati",
        "kn": "Kannada",
        "ks": "Kashmiri",
        "kok": "Konkani",
        "mai": "Maithili",
        "ml": "Malayalam",
        "mni": "Manipuri (Meitei)",
        "mr": "Marathi",
        "ne": "Nepali",
        "or": "Odia",
        "pa": "Punjabi",
        "sa": "Sanskrit",
        "sat": "Santali",
        "sd": "Sindhi",
        "ta": "Tamil",
        "te": "Telugu",
        "ur": "Urdu",
    }
