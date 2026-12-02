from fastapi.testclient import TestClient

from main import app

client = TestClient(app)


def test_health():
    r = client.get("/health")
    assert r.status_code == 200 and r.json()["provisions"] > 0


def test_search_matches_web_shape():
    r = client.get("/search", params={"q": "povolení", "jurisdiction": "CZ", "as_of": "2026-01-01", "k": 3})
    assert r.status_code == 200
    body = r.json()
    assert body["as_of"] == "2026-01-01"
    assert 0 < len(body["hits"]) <= 3
    hit = body["hits"][0]
    assert hit["provision"]["jurisdiction"] == "CZ" and hit["citation"] and hit["score"] > 0


def test_bad_jurisdiction_is_400():
    assert client.get("/search", params={"q": "x", "jurisdiction": "XX"}).status_code == 400
