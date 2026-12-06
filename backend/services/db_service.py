"""Database service supporting Firebase Firestore with persistent local demo fallback."""
import json
import tempfile
import threading
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional
from werkzeug.security import check_password_hash, generate_password_hash

from backend.config import Config

try:
    import firebase_admin
    from firebase_admin import auth as fb_auth
    from firebase_admin import credentials, firestore
except ImportError:  # pragma: no cover
    firebase_admin = None
    fb_auth = None
    credentials = None
    firestore = None


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


class DatabaseService:
    """Unified interface for Firestore (production) and local JSON store (demo mode)."""

    def __init__(self):
        self._lock = threading.Lock()
        self.firebase_enabled = False
        self.db = None
        self.data_dir = Config.DATA_DIR
        try:
            self.data_dir.mkdir(parents=True, exist_ok=True)
        except OSError:
            self.data_dir = Path(tempfile.gettempdir()) / "agrismart_runtime" / "data"
            self.data_dir.mkdir(parents=True, exist_ok=True)
        self.demo_file = self.data_dir / "demo_db.json"
        self._init_firebase()
        if not self.firebase_enabled:
            self._ensure_demo_db()

    def _init_firebase(self):
        if firebase_admin is None:
            return
        cred_obj = None

        # 1. Full JSON string in FIREBASE_CREDENTIALS_JSON (recommended for Vercel/Render)
        if Config.FIREBASE_CREDENTIALS_JSON:
            try:
                cred_info = json.loads(Config.FIREBASE_CREDENTIALS_JSON)
                cred_obj = credentials.Certificate(cred_info)
            except Exception as exc:
                print(f"[DB] Invalid FIREBASE_CREDENTIALS_JSON: {exc}")

        # 2. Individual env vars (FIREBASE_PROJECT_ID, FIREBASE_CLIENT_EMAIL, FIREBASE_PRIVATE_KEY)
        if cred_obj is None and Config.FIREBASE_PROJECT_ID and Config.FIREBASE_CLIENT_EMAIL and Config.FIREBASE_PRIVATE_KEY:
            private_key = Config.FIREBASE_PRIVATE_KEY.replace("\\n", "\n")
            if "YOUR_KEY" not in private_key:
                cred_obj = credentials.Certificate({
                    "type": "service_account",
                    "project_id": Config.FIREBASE_PROJECT_ID,
                    "client_email": Config.FIREBASE_CLIENT_EMAIL,
                    "private_key": private_key,
                    "token_uri": "https://oauth2.googleapis.com/token",
                })

        # 3. Local service account file path
        if cred_obj is None and Config.FIREBASE_CREDENTIALS_PATH:
            path_obj = Path(Config.FIREBASE_CREDENTIALS_PATH)
            if not path_obj.is_absolute():
                path_obj = Config.BASE_DIR / path_obj
            if path_obj.exists():
                cred_obj = credentials.Certificate(str(path_obj))

        if cred_obj is None:
            return

        try:
            if not firebase_admin._apps:
                firebase_admin.initialize_app(cred_obj)
            self.db = firestore.client()
            self.firebase_enabled = True
        except Exception as exc:  # pragma: no cover
            print(f"[DB] Firebase init failed, falling back to local store: {exc}")
            self.firebase_enabled = False

    def _seed_demo_data(self) -> Dict[str, Any]:
        now = datetime.now(timezone.utc)
        demo_uid = "demo_farmer"

        # Simulated 7-day sensor readings for demo_farmer
        sensor_readings = []
        moisture_series = [48, 44, 41, 38, 36, 33, 35]
        temp_series = [27, 28, 29, 30, 31, 30, 29]
        for idx, (m_val, t_val) in enumerate(zip(moisture_series, temp_series)):
            ts = (now - timedelta(days=6 - idx)).replace(hour=8, minute=30).isoformat()
            sensor_readings.append(
                {
                    "id": f"sr_seed_{idx + 1}",
                    "farmer_id": demo_uid,
                    "crop": "Tomato",
                    "soil_moisture": m_val,
                    "temperature": t_val,
                    "humidity": 62 + (idx % 4) * 3,
                    "soil_condition": "Dry - Irrigation Recommended" if m_val < 40 else "Optimal",
                    "water_liters_estimated": 420 - (idx * 15),
                    "source": "demo_seed",
                    "is_demo": True,
                    "timestamp": ts,
                }
            )

        return {
            "users": {
                demo_uid: {
                    "uid": demo_uid,
                    "email": "ramesh.patil@agrismart.demo",
                    "password_hash": generate_password_hash("Farmer@123"),
                    "full_name": "Ramesh Patil",
                    "mobile": "9876543210",
                    "created_at": (now - timedelta(days=30)).isoformat(),
                    "is_demo": True,
                }
            },
            "farmer_profiles": {
                demo_uid: {
                    "farmer_id": demo_uid,
                    "full_name": "Ramesh Patil",
                    "mobile": "9876543210",
                    "email": "ramesh.patil@agrismart.demo",
                    "state": "Maharashtra",
                    "district": "Nashik",
                    "preferred_language": "en",
                    "farm_size_acres": 2.5,
                    "main_crop": "Tomato",
                    "soil_type": "Black Cotton / Loamy",
                    "irrigation_method": "Drip Irrigation",
                    "updated_at": now.isoformat(),
                    "is_demo": True,
                }
            },
            "crop_detections": [
                {
                    "id": "det_seed_1",
                    "farmer_id": demo_uid,
                    "crop_type": "Tomato",
                    "prediction": "Tomato - Early Blight (Alternaria solani)",
                    "is_healthy": False,
                    "confidence": 87.4,
                    "mode": "demo",
                    "image_name": "tomato_early_blight.svg",
                    "symptoms": [
                        "Dark brown concentric rings ('target-board' spots) on older lower leaves.",
                        "Yellowing halo surrounding necrotic lesions.",
                    ],
                    "recommendations": [
                        "Remove and safely destroy heavily infected lower leaves away from the field.",
                        "Avoid overhead watering; prefer morning drip irrigation to keep foliage dry.",
                        "Consult your local Krishi Vigyan Kendra (KVK) or agronomist before applying fungicides.",
                    ],
                    "timestamp": (now - timedelta(days=2)).isoformat(),
                }
            ],
            "sensor_readings": sensor_readings,
            "weather_alerts": [
                {
                    "id": "wa_seed_1",
                    "district": "Nashik",
                    "state": "Maharashtra",
                    "severity": "moderate",
                    "title": "High Humidity Disease Risk (Sample Alert)",
                    "message": "Morning relative humidity above 78% may increase Early Blight risk in Tomato and Potato.",
                    "is_demo": True,
                    "timestamp": now.isoformat(),
                }
            ],
            "produce_listings": [
                {
                    "id": "prod_seed_1",
                    "farmer_id": demo_uid,
                    "farmer_name": "Ramesh Patil",
                    "crop": "Tomato",
                    "variety": "Hybrid Vaishali",
                    "quantity_quintals": 18.0,
                    "expected_price_per_quintal": 2150,
                    "state": "Maharashtra",
                    "district": "Nashik",
                    "harvest_date": (now + timedelta(days=3)).strftime("%Y-%m-%d"),
                    "organic_certified": False,
                    "status": "Available",
                    "is_demo": True,
                    "timestamp": (now - timedelta(days=1)).isoformat(),
                },
                {
                    "id": "prod_seed_2",
                    "farmer_id": "demo_farmer_2",
                    "farmer_name": "Sunita Deshmukh",
                    "crop": "Onion",
                    "variety": "Lasalgaon Red",
                    "quantity_quintals": 32.0,
                    "expected_price_per_quintal": 2400,
                    "state": "Maharashtra",
                    "district": "Nashik",
                    "harvest_date": now.strftime("%Y-%m-%d"),
                    "organic_certified": True,
                    "status": "Available",
                    "is_demo": True,
                    "timestamp": (now - timedelta(days=2)).isoformat(),
                },
            ],
            "buyer_enquiries": [],
            "chatbot_history": [
                {
                    "id": "chat_seed_1",
                    "farmer_id": demo_uid,
                    "language": "en",
                    "question": "How often should I irrigate tomato crops in summer?",
                    "answer": (
                        "For tomatoes on loamy soil using drip irrigation, maintain soil moisture between 45% and 70%. "
                        "Irrigate early morning or late evening to reduce evaporation loss. Check root-zone moisture "
                        "before watering and consult your local KVK for exact schedules based on local soil tests."
                    ),
                    "mode": "demo_faq",
                    "timestamp": (now - timedelta(days=1)).isoformat(),
                }
            ],
            "impact_metrics": {
                "simulated_baseline": {
                    "water_saved_liters": 148500,
                    "farmers_reached": 1240,
                    "images_analysed": 3890,
                    "listings_created": 412,
                    "advisories_generated": 6520,
                }
            },
        }

    def _ensure_demo_db(self):
        with self._lock:
            if not self.demo_file.exists():
                data = self._seed_demo_data()
                self._write_demo_db_unlocked(data)

    def _read_demo_db(self) -> Dict[str, Any]:
        with self._lock:
            if not self.demo_file.exists():
                data = self._seed_demo_data()
                self._write_demo_db_unlocked(data)
                return data
            with open(self.demo_file, "r", encoding="utf-8") as fh:
                return json.load(fh)

    def _write_demo_db_unlocked(self, data: Dict[str, Any]):
        with open(self.demo_file, "w", encoding="utf-8") as fh:
            json.dump(data, fh, indent=2, ensure_ascii=False)

    def _write_demo_db(self, data: Dict[str, Any]):
        with self._lock:
            self._write_demo_db_unlocked(data)

    # ---------- Auth & Farmer Profile ----------

    def register_farmer(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        email = payload["email"].strip().lower()
        password = payload["password"]
        full_name = payload["full_name"].strip()

        profile_doc = {
            "full_name": full_name,
            "mobile": payload["mobile"].strip(),
            "email": email,
            "state": payload["state"].strip(),
            "district": payload["district"].strip(),
            "preferred_language": payload.get("preferred_language", "en"),
            "farm_size_acres": float(payload.get("farm_size_acres", 2.0)),
            "main_crop": payload.get("main_crop", "Tomato"),
            "soil_type": payload.get("soil_type", "Loamy"),
            "irrigation_method": payload.get("irrigation_method", "Drip Irrigation"),
            "updated_at": utc_now_iso(),
        }

        if self.firebase_enabled:
            try:
                user_record = fb_auth.create_user(
                    email=email,
                    password=password,
                    display_name=full_name,
                )
                uid = user_record.uid
                user_doc = {
                    "uid": uid,
                    "email": email,
                    "full_name": full_name,
                    "mobile": profile_doc["mobile"],
                    "created_at": utc_now_iso(),
                }
                profile_doc["farmer_id"] = uid
                # Never store passwords in Firestore
                self.db.collection("users").document(uid).set(user_doc)
                self.db.collection("farmer_profiles").document(uid).set(profile_doc)
                return {"uid": uid, "profile": profile_doc, "mode": "firebase"}
            except Exception as exc:
                raise ValueError(f"Firebase registration failed: {exc}") from exc

        # Demo mode local persistence
        db = self._read_demo_db()
        for existing in db["users"].values():
            if existing["email"].lower() == email:
                raise ValueError("An account with this email already exists.")

        uid = f"farmer_{uuid.uuid4().hex[:10]}"
        db["users"][uid] = {
            "uid": uid,
            "email": email,
            "password_hash": generate_password_hash(password),
            "full_name": full_name,
            "mobile": profile_doc["mobile"],
            "created_at": utc_now_iso(),
            "is_demo": True,
        }
        profile_doc["farmer_id"] = uid
        profile_doc["is_demo"] = True
        db["farmer_profiles"][uid] = profile_doc
        self._write_demo_db(db)
        return {"uid": uid, "profile": profile_doc, "mode": "demo"}

    def login_farmer(self, email: str, password: str, firebase_id_token: Optional[str] = None) -> Dict[str, Any]:
        if self.firebase_enabled and firebase_id_token:
            try:
                decoded = fb_auth.verify_id_token(firebase_id_token)
                uid = decoded["uid"]
                profile = self.get_farmer_profile(uid)
                if not profile:
                    profile = {
                        "farmer_id": uid,
                        "email": decoded.get("email", email),
                        "full_name": decoded.get("name", "Farmer"),
                        "state": "Maharashtra",
                        "district": "Nashik",
                        "preferred_language": "en",
                        "farm_size_acres": 2.0,
                        "main_crop": "Tomato",
                    }
                    self.db.collection("farmer_profiles").document(uid).set(profile)
                return {"uid": uid, "profile": profile, "mode": "firebase"}
            except Exception as exc:
                raise ValueError(f"Invalid Firebase token: {exc}") from exc

        db = self._read_demo_db()
        email_clean = email.strip().lower()
        for uid, user in db["users"].items():
            if user["email"].lower() == email_clean:
                if check_password_hash(user["password_hash"], password):
                    profile = db["farmer_profiles"].get(uid, {})
                    return {"uid": uid, "profile": profile, "mode": "demo"}
                raise ValueError("Invalid email or password.")
        raise ValueError("No account found with this email. Try Demo Login or register.")

    def get_farmer_profile(self, farmer_id: str) -> Optional[Dict[str, Any]]:
        if self.firebase_enabled:
            doc = self.db.collection("farmer_profiles").document(farmer_id).get()
            return doc.to_dict() if doc.exists else None
        db = self._read_demo_db()
        return db["farmer_profiles"].get(farmer_id)

    def update_farmer_profile(self, farmer_id: str, updates: Dict[str, Any]) -> Dict[str, Any]:
        allowed_keys = {
            "full_name",
            "mobile",
            "state",
            "district",
            "preferred_language",
            "farm_size_acres",
            "main_crop",
            "soil_type",
            "irrigation_method",
        }
        clean_updates = {k: v for k, v in updates.items() if k in allowed_keys and v is not None}
        clean_updates["updated_at"] = utc_now_iso()

        if self.firebase_enabled:
            ref = self.db.collection("farmer_profiles").document(farmer_id)
            ref.set(clean_updates, merge=True)
            return ref.get().to_dict()

        db = self._read_demo_db()
        profile = db["farmer_profiles"].get(farmer_id, {"farmer_id": farmer_id})
        profile.update(clean_updates)
        db["farmer_profiles"][farmer_id] = profile
        if farmer_id in db["users"] and "full_name" in clean_updates:
            db["users"][farmer_id]["full_name"] = clean_updates["full_name"]
        self._write_demo_db(db)
        return profile

    # ---------- Generic Collection Helpers ----------

    def add_record(self, collection: str, record: Dict[str, Any]) -> Dict[str, Any]:
        record_copy = dict(record)
        record_copy.setdefault("timestamp", utc_now_iso())
        record_copy.setdefault("id", f"{collection[:3]}_{uuid.uuid4().hex[:10]}")

        if self.firebase_enabled:
            doc_ref = self.db.collection(collection).document(record_copy["id"])
            doc_ref.set(record_copy)
            return record_copy

        db = self._read_demo_db()
        db.setdefault(collection, [])
        db[collection].append(record_copy)
        self._write_demo_db(db)
        return record_copy

    def list_records(
        self,
        collection: str,
        farmer_id: Optional[str] = None,
        limit: int = 50,
    ) -> List[Dict[str, Any]]:
        if self.firebase_enabled:
            query = self.db.collection(collection)
            if farmer_id:
                query = query.where("farmer_id", "==", farmer_id)
            docs = query.stream()
            items = [d.to_dict() for d in docs]
            items.sort(key=lambda x: x.get("timestamp", ""), reverse=True)
            return items[:limit]

        db = self._read_demo_db()
        items = list(db.get(collection, []))
        if farmer_id:
            items = [item for item in items if item.get("farmer_id") == farmer_id]
        items.sort(key=lambda x: x.get("timestamp", ""), reverse=True)
        return items[:limit]

    def delete_record(
        self,
        collection: str,
        record_id: str,
        farmer_id: Optional[str] = None,
    ) -> bool:
        """Delete a single record by ID, scoped to farmer_id when provided."""
        if self.firebase_enabled:
            doc_ref = self.db.collection(collection).document(record_id)
            doc = doc_ref.get()
            if not doc.exists:
                return False
            data = doc.to_dict() or {}
            if farmer_id and data.get("farmer_id") != farmer_id:
                return False
            doc_ref.delete()
            return True

        db = self._read_demo_db()
        items = list(db.get(collection, []))
        new_items = []
        deleted = False
        for item in items:
            if item.get("id") == record_id and (not farmer_id or item.get("farmer_id") == farmer_id):
                deleted = True
                continue
            new_items.append(item)
        if deleted:
            db[collection] = new_items
            self._write_demo_db(db)
        return deleted

    def clear_records(self, collection: str, farmer_id: str) -> int:
        """Delete all records in a collection belonging to farmer_id."""
        if self.firebase_enabled:
            docs = list(self.db.collection(collection).where("farmer_id", "==", farmer_id).stream())
            for doc in docs:
                doc.reference.delete()
            return len(docs)

        db = self._read_demo_db()
        items = list(db.get(collection, []))
        remaining = [item for item in items if item.get("farmer_id") != farmer_id]
        removed_count = len(items) - len(remaining)
        if removed_count > 0:
            db[collection] = remaining
            self._write_demo_db(db)
        return removed_count

    def get_impact_statistics(self) -> Dict[str, Any]:
        """Return actual measured counts separated from simulated baseline indicators."""
        if self.firebase_enabled:
            farmers_count = len(list(self.db.collection("farmer_profiles").stream()))
            detections_count = len(list(self.db.collection("crop_detections").stream()))
            sensors_count = len(list(self.db.collection("sensor_readings").stream()))
            listings_count = len(list(self.db.collection("produce_listings").stream()))
            chats_count = len(list(self.db.collection("chatbot_history").stream()))
            simulated = {}
        else:
            db = self._read_demo_db()
            farmers_count = len(db.get("farmer_profiles", {}))
            detections_count = len(db.get("crop_detections", []))
            sensors_count = len(db.get("sensor_readings", []))
            listings_count = len(db.get("produce_listings", []))
            chats_count = len(db.get("chatbot_history", []))
            simulated = db.get("impact_metrics", {}).get("simulated_baseline", {})

        return {
            "actual_recorded": {
                "farmers_registered": farmers_count,
                "crop_images_analysed": detections_count,
                "sensor_readings_logged": sensors_count,
                "produce_listings_created": listings_count,
                "recommendations_generated": detections_count + sensors_count + chats_count,
            },
            "simulated_demonstration_impact": simulated,
            "database_mode": "firebase" if self.firebase_enabled else "demo",
        }


db_service = DatabaseService()
