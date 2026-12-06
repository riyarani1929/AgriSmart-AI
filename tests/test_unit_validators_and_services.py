"""Unit tests for validators, ML/symptom helpers, irrigation, weather, market, and assistant logic."""
from pathlib import Path

import pytest

from backend.config import Config
from backend.services.assistant_service import assistant_service
from backend.services.disease_service import disease_service
from backend.services.irrigation_service import irrigation_service
from backend.services.market_service import market_service
from backend.services.weather_service import weather_service
from backend.utils.validators import (
    allowed_image_file,
    sanitize_text,
    validate_email,
    validate_phone,
    validate_required_fields,
)
from tests.conftest import make_leaf_png_bytes


class TestValidators:
    def test_validate_email_valid_and_invalid(self):
        assert validate_email("farmer@agrismart.in") is True
        assert validate_email("ramesh.patil+1@gmail.com") is True
        assert validate_email("") is False
        assert validate_email("not-an-email") is False
        assert validate_email("farmer@missingtld") is False

    def test_validate_phone_indian_formats(self):
        assert validate_phone("9876543210") is True
        assert validate_phone("+91 98765-43210") is True
        assert validate_phone("12345") is False
        assert validate_phone("abcdefghij") is False

    def test_sanitize_text_edge_cases(self):
        assert sanitize_text(None) == ""
        assert sanitize_text("  Nashik  ") == "Nashik"
        very_long = "A" * 1200
        assert len(sanitize_text(very_long, max_len=500)) == 500

    def test_validate_required_fields(self):
        ok, err = validate_required_fields({"name": "Ramesh", "crop": "Tomato"}, ["name", "crop"])
        assert ok is True and err is None

        ok2, err2 = validate_required_fields({"name": "   "}, ["name", "crop"])
        assert ok2 is False and "name" in err2 and "crop" in err2

        ok3, err3 = validate_required_fields(None, ["name"])
        assert ok3 is False and "JSON" in err3

    def test_allowed_image_file_extensions(self):
        exts = Config.ALLOWED_IMAGE_EXTENSIONS
        assert allowed_image_file("leaf.png", exts) is True
        assert allowed_image_file("LEAF.JPEG", exts) is True
        assert allowed_image_file("virus.exe", exts) is False
        assert allowed_image_file("noextension", exts) is False


class TestDiseaseDetectionService:
    def test_rejects_blank_tiny_and_non_leaf_images(self, tmp_path):
        for mode, msg_fragment in [
            ("tiny", "too small"),
            ("blank", "blank"),
            ("blurry", "too blurry"),
            ("non_leaf", "No clear leaf"),
        ]:
            img_path = tmp_path / f"{mode}.png"
            img_path.write_bytes(make_leaf_png_bytes(mode).read())
            with pytest.raises(ValueError, match=msg_fragment):
                disease_service.analyze_leaf(img_path, "Okra", f"{mode}.png")

    def test_universal_vegetable_screening_and_organic_fertilizers(self, tmp_path):
        healthy_path = tmp_path / "leaf1.png"
        healthy_path.write_bytes(make_leaf_png_bytes("healthy").read())
        res_spinach = disease_service.analyze_leaf(healthy_path, "spinach", "leaf1.png")
        assert res_spinach["crop_type"] == "Spinach"
        assert res_spinach["is_healthy"] is True
        assert res_spinach["organic_bio_fertilizers"]["group"] == "Leafy Greens"

        mildew_path = tmp_path / "leaf2.png"
        mildew_path.write_bytes(make_leaf_png_bytes("powdery").read())
        res_peas = disease_service.analyze_leaf(mildew_path, "Peas", "leaf2.png")
        assert "Powdery Mildew" in res_peas["prediction"]
        assert any("Rhizobium" in item for item in res_peas["organic_bio_fertilizers"]["bio_fertilizers"])
        assert "Peas" in res_peas["assistant_prompt"]


class TestIrrigationService:
    def test_irrigation_bands_and_soil_adjustments(self):
        crit = irrigation_service.evaluate_reading(20, 35, crop="Tomato", soil_type="Sandy Loam")
        assert crit["soil_condition"] == "Critical Low"
        assert crit["urgency"] == "high"
        assert crit["estimated_water_liters_per_acre"] > 0
        assert "does not trigger automated valves" in crit["advisory_only_note"]

        opt = irrigation_service.evaluate_reading(55, 27, crop="Okra", soil_type="Loamy")
        assert opt["soil_condition"] == "Optimal"
        assert opt["estimated_water_liters_per_acre"] == 0

        over = irrigation_service.evaluate_reading(88, 25, crop="Spinach", soil_type="Clay")
        assert over["soil_condition"] == "Over-Saturated"
        assert "Pause Irrigation" in over["irrigation_status"]


class TestWeatherMarketAndAssistantServices:
    def test_weather_risk_alerts_thresholds(self):
        heat_wind = weather_service._build_alerts_and_advisories(
            temp=37.0, humidity=55.0, rain_prob=75.0, wind_kmh=25.0, crop="Brinjal"
        )
        assert {"heavy_rainfall", "high_temperature", "high_wind"}.issubset(
            {a["type"] for a in heat_wind["alerts"]}
        )

        fungal_risk = weather_service._build_alerts_and_advisories(
            temp=26.0, humidity=82.0, rain_prob=40.0, wind_kmh=10.0, crop="Tomato"
        )
        assert "disease_risk" in {a["type"] for a in fungal_risk["alerts"]}

        dry_risk = weather_service._build_alerts_and_advisories(
            temp=31.0, humidity=35.0, rain_prob=10.0, wind_kmh=10.0, crop="Chilli"
        )
        assert "low_rainfall" in {a["type"] for a in dry_risk["alerts"]}

        normal = weather_service._build_alerts_and_advisories(
            temp=26.0, humidity=55.0, rain_prob=25.0, wind_kmh=10.0, crop="Tomato"
        )
        assert normal["alerts"][0]["type"] == "normal"

    def test_market_strict_state_and_district_filtering(self):
        res = market_service.get_market_prices(crop="Tomato", state="Kerala", district="Wayanad")
        assert len(res["markets"]) >= 1
        assert all(m["state"] == "Kerala" and m["district"] == "Wayanad" for m in res["markets"])

        res_state = market_service.get_market_prices(crop="Cauliflower", state="Rajasthan", district="")
        assert len(res_state["markets"]) >= 1
        assert all(m["state"] == "Rajasthan" for m in res_state["markets"])

    def test_assistant_supports_all_indian_languages_offline(self):
        res_ta = assistant_service.ask("How to save water with drip irrigation?", language="ta")
        assert res_ta["language"] == "ta"
        assert "Tamil" in res_ta["answer"]

        res_invalid_lang = assistant_service.ask("Soil preparation tips?", language="zz")
        assert res_invalid_lang["language"] == "en"
        assert "Soil Health Card" in res_invalid_lang["answer"]
