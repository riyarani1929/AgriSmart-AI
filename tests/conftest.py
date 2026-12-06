"""Shared pytest fixtures for offline, isolated AgriSmart AI tests."""
import io
import os
import sys
from pathlib import Path

import pytest
from PIL import Image, ImageDraw

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from backend.app import create_app
from backend.config import Config
from backend.services.db_service import db_service


@pytest.fixture(autouse=True)
def isolated_env(tmp_path, monkeypatch):
    """Isolate database files to a fresh temp directory and disable external API keys."""
    data_dir = tmp_path / "data"
    upload_dir = tmp_path / "uploads"
    data_dir.mkdir(parents=True, exist_ok=True)
    upload_dir.mkdir(parents=True, exist_ok=True)

    monkeypatch.setattr(Config, "DATA_DIR", data_dir)
    monkeypatch.setattr(Config, "UPLOAD_FOLDER", upload_dir)
    monkeypatch.setattr(Config, "OPENWEATHER_API_KEY", "")
    monkeypatch.setattr(Config, "DATA_GOV_API_KEY", "")
    monkeypatch.setattr(Config, "GEMINI_API_KEY", "")
    monkeypatch.setattr(Config, "OPENAI_API_KEY", "")
    monkeypatch.setattr(Config, "IOT_DEVICE_API_KEY", "")

    monkeypatch.setattr(db_service, "firebase_enabled", False)
    monkeypatch.setattr(db_service, "db", None)
    monkeypatch.setattr(db_service, "data_dir", data_dir)
    monkeypatch.setattr(db_service, "demo_file", data_dir / "demo_db.json")
    db_service._ensure_demo_db()
    yield


@pytest.fixture()
def client():
    """Flask test client with testing mode enabled."""
    app = create_app()
    app.config["TESTING"] = True
    with app.test_client() as test_client:
        yield test_client


def make_leaf_png_bytes(mode: str = "healthy", size=(160, 160)) -> io.BytesIO:
    """Create deterministic in-memory PNG images for leaf & edge-case screening tests."""
    if mode == "blank":
        img = Image.new("RGB", size, (255, 255, 255))
    elif mode == "tiny":
        img = Image.new("RGB", (32, 32), (50, 140, 60))
    elif mode == "blurry":
        # Smooth low-gradient shift: high enough global stddev (> 0.03) but ultra-low pixel gradient (< 0.35)
        img = Image.new("RGB", size)
        draw = ImageDraw.Draw(img)
        for y in range(size[1]):
            delta = int((y / max(size[1] - 1, 1)) * 36)
            draw.line([(0, y), (size[0] - 1, y)], fill=(70 + delta, 130 + delta, 70 + delta))
    elif mode == "non_leaf":
        # Crisp, high-contrast blue/magenta checkerboard with zero leaf-colored pixels
        img = Image.new("RGB", size, (20, 60, 220))
        draw = ImageDraw.Draw(img)
        for y in range(0, size[1], 12):
            for x in range(0, size[0], 12):
                if ((x // 12) + (y // 12)) % 2 == 0:
                    draw.rectangle([x, y, x + 10, y + 10], fill=(195, 35, 190))
    else:
        img = Image.new("RGB", size, (242, 246, 240))
        draw = ImageDraw.Draw(img)
        w, h = size
        draw.polygon(
            [(w // 2, 14), (w - 30, 48), (w - 20, h // 2), (w - 34, h - 34), (w // 2, h - 14), (34, h - 34), (20, h // 2), (30, 48)],
            fill=(52, 134, 58),
        )
        draw.line([(w // 2, 20), (w // 2, h - 20)], fill=(190, 224, 155), width=3)
        if mode == "powdery":
            draw.ellipse([52, 52, 108, 108], fill=(242, 246, 242))
        elif mode == "yellow":
            draw.ellipse([48, 48, 114, 114], fill=(224, 204, 62))
        elif mode == "dark_spot":
            draw.ellipse([44, 44, 116, 116], fill=(42, 36, 28))

    buf = io.BytesIO()
    img.save(buf, format="PNG")
    buf.seek(0)
    return buf
