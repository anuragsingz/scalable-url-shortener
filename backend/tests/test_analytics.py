from __future__ import annotations

from fastapi.testclient import TestClient


def test_click_analytics_overview_and_timeline(
    client: TestClient, auth_headers: dict[str, str]
) -> None:
    created = client.post(
        "/api/v1/urls",
        headers=auth_headers,
        json={"original_url": "https://fastapi.tiangolo.com", "custom_alias": "fastapi-docs"},
    )
    assert created.status_code == 201
    url_id = created.json()["id"]

    # Simulate visits from two different devices/browsers & referrers
    client.get(
        "/fastapi-docs",
        follow_redirects=False,
        headers={
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/124.0.0.0 Safari/537.36",
            "Referer": "https://github.com/tiangolo/fastapi",
        },
    )
    client.get(
        "/fastapi-docs",
        follow_redirects=False,
        headers={
            "User-Agent": "Mozilla/5.0 (iPhone; CPU iPhone OS 17_4 like Mac OS X) Mobile Safari/604.1",
            "Referer": "https://news.ycombinator.com/",
        },
    )
    # Same visitor repeats -> unique visitors stays 2
    client.get(
        "/fastapi-docs",
        follow_redirects=False,
        headers={
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/124.0.0.0 Safari/537.36",
            "Referer": "https://github.com/tiangolo/fastapi",
        },
    )

    detail = client.get(f"/api/v1/analytics/{url_id}", headers=auth_headers)
    assert detail.status_code == 200
    d = detail.json()
    assert d["total_clicks"] == 3
    assert d["unique_visitors"] == 2
    assert len(d["recent_clicks"]) == 3
    device_names = {item["name"] for item in d["device_distribution"]}
    assert "desktop" in device_names
    assert "mobile" in device_names
    ref_names = {item["name"] for item in d["top_referrers"]}
    assert "github.com" in ref_names
    assert "news.ycombinator.com" in ref_names

    # Overview
    overview = client.get("/api/v1/analytics/overview?granularity=day&days=7", headers=auth_headers)
    assert overview.status_code == 200
    ov = overview.json()
    assert ov["total_urls"] == 1
    assert ov["active_urls"] == 1
    assert ov["total_clicks"] == 3
    assert ov["unique_visitors"] == 2
    assert len(ov["timeline"]) == 7

    # Weekly & monthly timelines
    wk = client.get(
        f"/api/v1/analytics/{url_id}/timeline?granularity=week", headers=auth_headers
    )
    assert wk.status_code == 200
    assert wk.json()["total_clicks"] == 3
    assert len(wk.json()["points"]) == 12

    mo = client.get(
        f"/api/v1/analytics/{url_id}/timeline?granularity=month", headers=auth_headers
    )
    assert mo.status_code == 200
    assert mo.json()["total_clicks"] == 3
    assert len(mo.json()["points"]) == 12
