"""Main Flask application factory and entry point for AgriSmart AI."""
import os
import site
import socket
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

# Only load local venv site-packages when running locally outside serverless/containers
if not (os.environ.get("VERCEL") or os.environ.get("AWS_LAMBDA_FUNCTION_NAME")):
    _venv_site = ROOT_DIR / "venv" / "Lib" / "site-packages"
    if _venv_site.exists():
        site.addsitedir(str(_venv_site))

if sys.stdout is None or sys.stderr is None:
    _log_dir = (
        Path("/tmp") / "agrismart_logs"
        if os.environ.get("VERCEL")
        else (ROOT_DIR / "backend" / "data")
    )
    _log_dir.mkdir(parents=True, exist_ok=True)
    _log_file = open(_log_dir / "server.log", "a", encoding="utf-8", buffering=1)
    if sys.stdout is None:
        sys.stdout = _log_file
    if sys.stderr is None:
        sys.stderr = _log_file

from flask import Flask, send_from_directory
from flask_cors import CORS

from backend.config import Config
from backend.routes.assistant_routes import assistant_bp
from backend.routes.auth_routes import auth_bp
from backend.routes.dashboard_routes import dashboard_bp
from backend.routes.disease_routes import disease_bp
from backend.routes.sensor_routes import sensor_bp
from backend.routes.weather_market_routes import weather_market_bp
from backend.utils.validators import error_response


def create_app() -> Flask:
    app = Flask(
        __name__,
        static_folder=str(Config.FRONTEND_DIR),
        static_url_path="",
    )
    app.config["SECRET_KEY"] = Config.SECRET_KEY
    app.config["MAX_CONTENT_LENGTH"] = Config.MAX_CONTENT_LENGTH

    CORS(app, resources={r"/api/*": {"origins": "*"}})

    # Register modular blueprints
    app.register_blueprint(auth_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(disease_bp)
    app.register_blueprint(sensor_bp)
    app.register_blueprint(weather_market_bp)
    app.register_blueprint(assistant_bp)

    @app.get("/")
    def serve_index():
        return send_from_directory(app.static_folder, "index.html")

    @app.get("/api/health")
    def health_check():
        return {"status": "ok", "service": "AgriSmart AI"}

    @app.errorhandler(404)
    def handle_404(err):
        return error_response("Requested resource or endpoint was not found.", 404)

    @app.errorhandler(413)
    def handle_413(err):
        return error_response("Uploaded image exceeds the 8 MB limit.", 413)

    @app.errorhandler(500)
    def handle_500(err):
        return error_response("An unexpected server error occurred.", 500)

    return app


app = create_app()


def _is_port_in_use(host: str, port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.settimeout(0.5)
        return sock.connect_ex((host, port)) == 0


if __name__ == "__main__":
    host = os.environ.get("HOST", "0.0.0.0" if os.environ.get("PORT") else "127.0.0.1")
    port = int(os.environ.get("PORT", Config.PORT))
    if _is_port_in_use(host, port):
        print(f"AgriSmart AI is already running on http://{host}:{port}")
    else:
        app.run(host=host, port=port, debug=False, threaded=True)
