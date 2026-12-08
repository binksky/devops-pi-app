from app import app


def client():
    app.config["TESTING"] = True
    return app.test_client()


def test_index():
    r = client().get("/")
    assert r.status_code == 200
    assert b"Windows" in r.data


def test_health():
    r = client().get("/health")
    assert r.status_code == 200
    assert r.get_json() == {"status": "ok"}


def test_version():
    r = client().get("/api/version")
    assert "version" in r.get_json()
