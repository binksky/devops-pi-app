import os
import platform
from flask import Flask, jsonify

app = Flask(__name__)
VERSION = os.environ.get("APP_VERSION", "dev")


@app.route("/")
def index():
    return f"<h1>DevOps sur Raspberry Pi - mis a jour automatiquement</h1><p>Version {VERSION} sur {platform.machine()}</p>"


@app.route("/health")
def health():
    return jsonify(status="ok")


@app.route("/api/version")
def version():
    return jsonify(version=VERSION, arch=platform.machine())
