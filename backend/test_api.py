from fastapi.testclient import TestClient
from main import app

client = TestClient(app)

def test_health():
    assert client.get("/health").json()["inference_enabled"] is False

def test_valid_sample():
    r = client.post("/api/screening/validate", json={"language":"Hindi","text":"काल्पनिक उदाहरण","fictional":True})
    assert r.status_code == 200
    assert r.json()["predictions"] is None

def test_invalid_samples():
    for data in [{"language":"English","text":" ","fictional":True},
                 {"language":"French","text":"example","fictional":True},
                 {"language":"English","text":"example","fictional":False},
                 {"language":"English","text":"x"*4001,"fictional":True}]:
        r = client.post("/api/screening/validate", json=data)
        assert r.status_code == 422
        assert r.json() == {"detail":"Invalid demonstration input."}

def test_temporal():
    assert client.get("/api/temporal/demo?period=Daily").json()["fictional"]
    assert client.get("/api/temporal/demo?period=Yearly").status_code == 422

def test_evaluation():
    assert client.get("/api/evaluation").json()["results"] == []
