from app import app


def client():
    app.config["TESTING"] = True
    return app.test_client()


def test_index():
    r = client().get("/")
    assert r.status_code == 200
    assert b"DevOps" in r.data


def test_health():
    r = client().get("/health")
    assert r.status_code == 200
    assert r.get_json() == {"status": "ok"}


def test_version():
    r = client().get("/api/version")
    assert "version" in r.get_json()
    

def test_metrics():
    c = client()
    c.get("/")
    r = c.get("/metrics")
    assert r.status_code == 200
    assert b'app_requests_total{endpoint="/"}' in r.data
    assert b"app_info" in r.data
