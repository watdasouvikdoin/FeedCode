API = "/api/v1/stats"

VULNERABLE = (
    "def find(db, name, cache=[]):\n"
    "    return db.execute(f\"SELECT * FROM users WHERE name = '{name}'\")\n"
)
INSECURE = "import hashlib\nAPI_KEY = 'abcdef123456'\nh = hashlib.md5(b'x')\n"


def test_empty_stats(client, auth_headers):
    body = client.get(API, headers=auth_headers).json()
    assert body["total_reviews"] == 0 and body["total_comments"] == 0
    assert body["by_severity"] == {"critical": 0, "major": 0, "minor": 0, "info": 0}
    assert set(body["by_category"]) == {
        "bug",
        "security",
        "performance",
        "style",
        "testing",
        "maintainability",
    }
    assert body["top_categories"] == []


def test_stats_count_only_own_comments(client, auth_headers, other_headers):
    client.post("/api/v1/reviews", json={"code": VULNERABLE}, headers=auth_headers)
    client.post("/api/v1/reviews", json={"code": INSECURE}, headers=auth_headers)
    client.post("/api/v1/reviews", json={"code": INSECURE}, headers=other_headers)

    body = client.get(API, headers=auth_headers).json()
    assert body["total_reviews"] == 2
    # VULNERABLE: sql injection (critical/security) + mutable default (major/bug)
    # INSECURE: hard-coded key (critical/security) + md5 (major/security)
    assert body["by_severity"]["critical"] == 2
    assert body["by_category"]["security"] == body["total_comments"] - 1
    assert body["top_categories"][0] == {
        "category": "security",
        "count": body["by_category"]["security"],
    }
    assert body["top_categories"][1] == {"category": "bug", "count": 1}

    other = client.get(API, headers=other_headers).json()
    assert other["total_reviews"] == 1


def test_stats_requires_auth(client):
    assert client.get(API).status_code == 401
