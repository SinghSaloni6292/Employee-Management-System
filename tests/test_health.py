from fastapi.testclient import TestClient


def test_health_check_success(client: TestClient) -> None:
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {
        "status": "healthy",
        "database": "connected",
        "detail": None,
    }


def test_health_check_database_failure(failing_db_client: TestClient) -> None:
    response = failing_db_client.get("/health")
    assert response.status_code == 503
    data = response.json()
    assert data["status"] == "unhealthy"
    assert data["database"] == "disconnected"
    assert "detail" in data


def test_dashboard_ui_served(client: TestClient) -> None:
    response = client.get("/")
    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]
    assert "Employee Management System" in response.text

    css_response = client.get("/static/styles.css")
    assert css_response.status_code == 200
