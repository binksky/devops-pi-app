import os
import platform

from flask import Flask, jsonify
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Gauge, generate_latest

app = Flask(__name__)
VERSION = os.environ.get("APP_VERSION", "dev")
COMMIT = os.environ.get("GIT_COMMIT", "dev")

REQUESTS = Counter("app_requests_total", "Requetes HTTP recues", ["endpoint"])
INFO = Gauge("app_info", "Version deployee", ["version", "commit"])
INFO.labels(version=VERSION, commit=COMMIT).set(1)


@app.route("/")
def index():
    REQUESTS.labels(endpoint="/").inc()
    return (
        "<h1>DevOps sur Raspberry Pi - mis a jour automatiquement</h1>"
        f"<p>Version {VERSION} sur {platform.machine()}</p>"
    )


@app.route("/health")
def health():
    REQUESTS.labels(endpoint="/health").inc()
    return jsonify(status="ok")


@app.route("/api/version")
def version():
    REQUESTS.labels(endpoint="/api/version").inc()
    return jsonify(version=VERSION, commit=COMMIT, arch=platform.machine())


@app.route("/metrics")
def metrics():
    return generate_latest(), 200, {"Content-Type": CONTENT_TYPE_LATEST}

# DEMO Quality Gate : code volontairement mauvais (a supprimer apres)
DB_PASSWORD = "admin123"


@app.route("/debug")
def debug():
    return jsonify(password=DB_PASSWORD)
