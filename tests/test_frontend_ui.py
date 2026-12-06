"""Frontend component, HTML structure, local asset, and multilingual integrity tests."""
import re
from pathlib import Path

from backend.config import Config

FRONTEND_DIR = Config.FRONTEND_DIR
HTML_PAGES = [
    "index.html",
    "dashboard.html",
    "crop-detection.html",
    "irrigation.html",
    "weather.html",
    "market.html",
    "assistant.html",
    "profile.html",
]


class TestFrontendPagesAndAssets:
    def test_all_pages_serve_200_and_have_no_demo_banners(self, client):
        for page in HTML_PAGES:
            resp = client.get(f"/{page}")
            assert resp.status_code == 200, f"{page} failed to load"
            html = resp.get_data(as_text=True)
            for forbidden in ("DEMO MODE", "DEMO DATA", "SAMPLE WEATHER DATA", "SAMPLE FAQ MODE", "globalDbModeBadge", "authModeNotice"):
                assert forbidden not in html, f"{forbidden} unexpectedly found in {page}"

    def test_referenced_local_assets_exist(self):
        asset_pattern = re.compile(r'(?:src|href)="(/[^"#?]+)"')
        for page in HTML_PAGES:
            html = (FRONTEND_DIR / page).read_text(encoding="utf-8")
            for rel_path in asset_pattern.findall(html):
                if rel_path.startswith("/api/"):
                    continue
                target = FRONTEND_DIR / rel_path.lstrip("/")
                assert target.exists(), f"Missing local asset {rel_path} referenced in {page}"

    def test_crop_inputs_have_no_default_vegetable_and_required_components_exist(self):
        disease_html = (FRONTEND_DIR / "crop-detection.html").read_text(encoding="utf-8")
        assert 'id="cropTypeInput"' in disease_html
        assert 'id="cropTypeSelect"' not in disease_html
        assert 'id="organicFertilizerBox"' in disease_html
        assert 'id="askAssistantSolutionBtn"' in disease_html
        assert 'id="clearDiseaseHistoryBtn"' in disease_html

        irrigation_html = (FRONTEND_DIR / "irrigation.html").read_text(encoding="utf-8")
        assert 'id="simCrop"' in irrigation_html
        assert '<select id="simCrop"' not in irrigation_html
        assert 'id="clearSensorHistoryBtn"' in irrigation_html

        weather_html = (FRONTEND_DIR / "weather.html").read_text(encoding="utf-8")
        assert 'id="wxState"' in weather_html and 'id="wxDistrict"' in weather_html and 'id="wxCrop"' in weather_html
        assert '<select id="wxCrop"' not in weather_html

        market_html = (FRONTEND_DIR / "market.html").read_text(encoding="utf-8")
        assert 'id="mktCrop"' in market_html and 'id="prodCrop"' in market_html
        assert '<select id="mktCrop"' not in market_html and '<select id="prodCrop"' not in market_html

    def test_i18n_and_india_locations_completeness(self):
        i18n_js = (FRONTEND_DIR / "js" / "i18n.js").read_text(encoding="utf-8")
        for lang_code in Config.ASSISTANT_LANGUAGES:
            assert f'code: "{lang_code}"' in i18n_js, f"Missing language code {lang_code} in i18n.js"

        loc_js = (FRONTEND_DIR / "js" / "india-locations.js").read_text(encoding="utf-8")
        for state in ("Maharashtra", "Kerala", "Punjab", "Uttar Pradesh", "Tamil Nadu", "Delhi"):
            assert f'"{state}":' in loc_js
