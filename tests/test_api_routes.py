"""API route integration tests using Flask test client and mocked external services."""
from unittest.mock import MagicMock, patch

from backend.config import Config
from tests.conftest import make_leaf_png_bytes


class TestAuthAndProfileAPI:
    def test_register_login_and_profile_lifecycle(self, client):
        # Missing required fields -> 400
        bad = client.post("/api/register", json={"full_name": "Only Name"})
        assert bad.status_code == 400

        # Invalid email & short password -> 400
        bad_email = client.post("/api/register", json={
            "full_name": "Asha More", "mobile": "9876543210", "email": "bad",
            "password": "password123", "state": "Maharashtra", "district": "Pune",
        })
        assert bad_email.status_code == 400

        # Valid registration -> 201
        reg = client.post("/api/register", json={
            "full_name": "Asha More", "mobile": "9876543210", "email": "asha@agrismart.in",
            "password": "password123", "state": "Maharashtra", "district": "Pune",
            "preferred_language": "ta", "farm_size_acres": 3.5, "main_crop": "Brinjal",
        })
        assert reg.status_code == 201
        farmer_id = reg.get_json()["farmer_id"]
        assert reg.get_json()["profile"]["preferred_language"] == "ta"

        # Duplicate email -> 409
        dup = client.post("/api/register", json={
            "full_name": "Asha More", "mobile": "9876543210", "email": "asha@agrismart.in",
            "password": "password123", "state": "Maharashtra", "district": "Pune",
        })
        assert dup.status_code == 409

        # Wrong password -> 401; correct login -> 200
        assert client.post("/api/login", json={"email": "asha@agrismart.in", "password": "wrong"}).status_code == 401
        ok_login = client.post("/api/login", json={"email": "asha@agrismart.in", "password": "password123"})
        assert ok_login.status_code == 200 and ok_login.get_json()["farmer_id"] == farmer_id

        # Profile update validation & success
        assert client.put("/api/farmer-profile", json={"farmer_id": farmer_id, "preferred_language": "invalid"}).status_code == 400
        upd = client.put("/api/farmer-profile", json={"farmer_id": farmer_id, "preferred_language": "bn", "farm_size_acres": 4.0})
        assert upd.status_code == 200 and upd.get_json()["profile"]["preferred_language"] == "bn"

        assert client.get("/api/farmer-profile?farmer_id=nonexistent_id").status_code == 404
        assert client.post("/api/logout").status_code == 200


class TestDiseaseDetectionAndHistoryAPI:
    def test_detect_upload_error_cases_and_delete_history(self, client):
        # No file or sample -> 400
        assert client.post("/api/detect-disease", data={"crop_type": "Tomato"}).status_code == 400

        # Unsupported extension -> 400
        bad_ext = client.post(
            "/api/detect-disease",
            data={"crop_type": "Tomato", "image": (make_leaf_png_bytes("healthy"), "notes.txt")},
            content_type="multipart/form-data",
        )
        assert bad_ext.status_code == 400

        # Valid uploaded leaf PNG -> 200
        ok = client.post(
            "/api/detect-disease",
            data={"crop_type": "Okra", "farmer_id": "test_f1", "image": (make_leaf_png_bytes("powdery"), "leaf.png")},
            content_type="multipart/form-data",
        )
        assert ok.status_code == 200
        body = ok.get_json()
        assert "Powdery Mildew" in body["result"]["prediction"]
        assert body["result"]["organic_bio_fertilizers"]["crop"] == "Okra"
        rec_id = body["record"]["id"]

        # Delete single & 404 on repeat
        assert client.delete(f"/api/disease-history/{rec_id}?farmer_id=test_f1").status_code == 200
        assert client.delete(f"/api/disease-history/{rec_id}?farmer_id=test_f1").status_code == 404

        # Add & clear all
        client.post(
            "/api/detect-disease",
            data={"crop_type": "Spinach", "farmer_id": "test_f1", "image": (make_leaf_png_bytes("healthy"), "s.png")},
            content_type="multipart/form-data",
        )
        clr = client.delete("/api/disease-history?farmer_id=test_f1")
        assert clr.status_code == 200 and clr.get_json()["deleted_count"] == 1
        assert client.get("/api/disease-history?farmer_id=test_f1").get_json()["history"] == []


class TestSensorAndDashboardAPI:
    def test_sensor_validation_iot_auth_and_clear_history(self, client, monkeypatch):
        # Missing/invalid values -> 400
        assert client.post("/api/sensor-data", json={"soil_moisture": 150, "temperature": 28}).status_code == 400
        assert client.post("/api/sensor-data", json={"soil_moisture": "dry", "temperature": 28}).status_code == 400

        # Device API key enforcement -> 401 when missing
        monkeypatch.setattr(Config, "IOT_DEVICE_API_KEY", "secret-esp32-key")
        assert client.post("/api/sensor-data", json={"soil_moisture": 40, "temperature": 28}).status_code == 401

        ok = client.post(
            "/api/sensor-data",
            headers={"X-Device-Key": "secret-esp32-key"},
            json={"farmer_id": "iot_f1", "soil_moisture": 34, "temperature": 31, "crop": "Brinjal"},
        )
        assert ok.status_code == 201
        reading_id = ok.get_json()["reading"]["id"]

        assert client.delete(f"/api/sensor-history/{reading_id}?farmer_id=iot_f1").status_code == 200
        assert client.delete("/api/sensor-history?farmer_id=iot_f1").status_code == 200

        dash = client.get("/api/dashboard?farmer_id=iot_f1")
        assert dash.status_code == 200
        assert dash.get_json()["latest_sensor"] is None


class TestExternalAPIMocksAndMarketAssistant:
    def test_weather_uses_mocked_openweather_api(self, client, monkeypatch):
        monkeypatch.setattr(Config, "OPENWEATHER_API_KEY", "fake-owm-key")

        cur_resp = MagicMock(status_code=200)
        cur_resp.json.return_value = {
            "main": {"temp": 36.2, "humidity": 78},
            "wind": {"speed": 4.0},
            "weather": [{"description": "heavy rain"}],
        }
        fc_resp = MagicMock(status_code=200)
        fc_resp.json.return_value = {
            "list": [{"dt_txt": "2026-12-07 09:00:00", "main": {"temp": 33.0, "humidity": 72}, "pop": 0.8, "weather": [{"main": "Rain"}]}]
        }

        with patch("backend.services.weather_service.requests.get", side_effect=[cur_resp, fc_resp]):
            res = client.get("/api/weather?state=Maharashtra&district=Nashik&crop=Tomato")
        assert res.status_code == 200
        wx = res.get_json()["weather"]
        assert wx["is_demo"] is False
        assert wx["current"]["temperature_c"] == 36.2
        assert any(a["type"] == "high_temperature" for a in wx["alerts"])

    def test_market_uses_mocked_agmarknet_api_and_produce_crud(self, client, monkeypatch):
        monkeypatch.setattr(Config, "DATA_GOV_API_KEY", "fake-gov-key")
        gov_resp = MagicMock(status_code=200)
        gov_resp.json.return_value = {
            "records": [{"state": "Maharashtra", "district": "Pune", "market": "Pune APMC", "min_price": "1900", "max_price": "2600", "modal_price": "2300"}]
        }

        with patch("backend.services.market_service.requests.get", return_value=gov_resp):
            res = client.get("/api/market-prices?crop=Tomato&state=Maharashtra&district=Pune")
        assert res.status_code == 200
        assert res.get_json()["market_data"]["is_demo"] is False
        assert res.get_json()["market_data"]["markets"][0]["modal_price"] == 2300

        # Invalid produce -> 400; valid -> 201 + delete -> 200
        assert client.post("/api/produce-listings", json={"crop": "Okra", "quantity_quintals": -5, "expected_price_per_quintal": 2000, "state": "MP", "district": "Indore"}).status_code == 400
        created = client.post("/api/produce-listings", json={"farmer_id": "mkt_f1", "crop": "Okra", "quantity_quintals": 8, "expected_price_per_quintal": 2500, "state": "MP", "district": "Indore"})
        assert created.status_code == 201
        lid = created.get_json()["listing"]["id"]
        assert client.delete(f"/api/produce-listings/{lid}?farmer_id=mkt_f1").status_code == 200

        assert client.post("/api/buyer-enquiries", json={"buyer_name": "FPO"}).status_code == 400

    def test_assistant_mocked_gemini_and_history_clear(self, client, monkeypatch):
        assert client.post("/api/assistant", json={"question": "   "}).status_code == 400

        monkeypatch.setattr(Config, "GEMINI_API_KEY", "fake-gemini-key")
        gem_resp = MagicMock()
        gem_resp.raise_for_status.return_value = None
        gem_resp.json.return_value = {
            "candidates": [{"content": {"parts": [{"text": "Use morning drip irrigation and consult your local KVK."}]}}]
        }

        with patch("backend.services.assistant_service.requests.post", return_value=gem_resp):
            res = client.post("/api/assistant", json={"farmer_id": "chat_f1", "language": "hi", "question": "सिंचाई सलाह?"})
        assert res.status_code == 200
        assert res.get_json()["reply"]["mode"] == "gemini"

        assert client.delete("/api/assistant/history?farmer_id=chat_f1").status_code == 200
        assert client.get("/api/assistant/history?farmer_id=chat_f1").get_json()["history"] == []

    def test_health_docs_impact_and_404(self, client):
        assert client.get("/api/health").get_json()["status"] == "ok"
        assert len(client.get("/api/docs").get_json()["endpoints"]) >= 12
        assert "actual_recorded" in client.get("/api/impact").get_json()["impact"]
        assert client.get("/api/does-not-exist").status_code == 404
