import csv
import io

from fastapi.testclient import TestClient


def _sample_employee(**overrides) -> dict:
    payload = {
        "name": "Alice Johnson",
        "email": "alice.johnson@company.com",
        "department": "Engineering",
        "designation": "Backend Engineer",
        "salary": "85000.00",
        "joining_date": "2024-03-15",
    }
    payload.update(overrides)
    return payload


def test_create_employee_success(client: TestClient) -> None:
    response = client.post("/employees", json=_sample_employee())
    assert response.status_code == 201
    data = response.json()
    assert data["id"] == 1
    assert data["name"] == "Alice Johnson"
    assert data["email"] == "alice.johnson@company.com"
    assert data["department"] == "Engineering"
    assert data["designation"] == "Backend Engineer"
    assert float(data["salary"]) == 85000.00
    assert data["joining_date"] == "2024-03-15"
    assert data["created_at"] is not None
    assert data["updated_at"] is not None


def test_create_employee_duplicate_email(client: TestClient) -> None:
    first = client.post("/employees", json=_sample_employee())
    assert first.status_code == 201

    # Duplicate email with different casing should still be rejected.
    second = client.post(
        "/employees",
        json=_sample_employee(name="Alice Clone", email="ALICE.JOHNSON@company.com"),
    )
    assert second.status_code == 409
    assert "already exists" in second.json()["detail"].lower()


def test_create_employee_invalid_payloads(client: TestClient) -> None:
    # Invalid email format
    res_bad_email = client.post("/employees", json=_sample_employee(email="not-an-email"))
    assert res_bad_email.status_code == 422

    # Salary <= 0
    res_zero_salary = client.post("/employees", json=_sample_employee(salary=0))
    assert res_zero_salary.status_code == 422

    res_negative_salary = client.post("/employees", json=_sample_employee(salary=-500))
    assert res_negative_salary.status_code == 422

    # Blank whitespace-only name
    res_blank_name = client.post("/employees", json=_sample_employee(name="   "))
    assert res_blank_name.status_code == 422

    # Invalid joining_date
    res_bad_date = client.post("/employees", json=_sample_employee(joining_date="15-03-2024"))
    assert res_bad_date.status_code == 422

    # Missing required field
    incomplete = _sample_employee()
    del incomplete["department"]
    res_missing = client.post("/employees", json=incomplete)
    assert res_missing.status_code == 422


def test_list_employees_pagination_and_filtering(client: TestClient) -> None:
    records = [
        _sample_employee(name="Emp 1", email="emp1@company.com", department="Engineering", designation="Backend Engineer"),
        _sample_employee(name="Emp 2", email="emp2@company.com", department="Engineering", designation="Frontend Engineer"),
        _sample_employee(name="Emp 3", email="emp3@company.com", department="Engineering", designation="Backend Engineer"),
        _sample_employee(name="Emp 4", email="emp4@company.com", department="HR", designation="Recruiter"),
        _sample_employee(name="Emp 5", email="emp5@company.com", department="Finance", designation="Analyst"),
    ]
    for record in records:
        res = client.post("/employees", json=record)
        assert res.status_code == 201

    # Page 1, page_size 2
    page1 = client.get("/employees?page=1&page_size=2")
    assert page1.status_code == 200
    body1 = page1.json()
    assert body1["total"] == 5
    assert body1["page"] == 1
    assert body1["page_size"] == 2
    assert body1["total_pages"] == 3
    assert len(body1["items"]) == 2
    assert [e["name"] for e in body1["items"]] == ["Emp 1", "Emp 2"]

    # Page 3, page_size 2
    page3 = client.get("/employees?page=3&page_size=2")
    assert page3.status_code == 200
    assert [e["name"] for e in page3.json()["items"]] == ["Emp 5"]

    # Filter by department (case-insensitive)
    eng = client.get("/employees?department=engineering")
    assert eng.status_code == 200
    assert eng.json()["total"] == 3

    # Filter by department and designation
    backend_eng = client.get("/employees?department=Engineering&designation=Backend%20Engineer")
    assert backend_eng.status_code == 200
    assert backend_eng.json()["total"] == 2
    assert [e["name"] for e in backend_eng.json()["items"]] == ["Emp 1", "Emp 3"]


def test_get_employee_by_id_and_not_found(client: TestClient) -> None:
    created = client.post("/employees", json=_sample_employee()).json()
    emp_id = created["id"]

    res = client.get(f"/employees/{emp_id}")
    assert res.status_code == 200
    assert res.json()["email"] == "alice.johnson@company.com"

    not_found = client.get("/employees/9999")
    assert not_found.status_code == 404
    assert "not found" in not_found.json()["detail"].lower()

    invalid_id = client.get("/employees/0")
    assert invalid_id.status_code == 422


def test_update_employee_success_and_edge_cases(client: TestClient) -> None:
    emp1 = client.post("/employees", json=_sample_employee(email="emp1@company.com")).json()
    emp2 = client.post("/employees", json=_sample_employee(name="Bob", email="emp2@company.com")).json()

    # Partial update
    res_update = client.put(
        f"/employees/{emp1['id']}",
        json={"designation": "Staff Engineer", "salary": "120000.00"},
    )
    assert res_update.status_code == 200
    updated = res_update.json()
    assert updated["designation"] == "Staff Engineer"
    assert float(updated["salary"]) == 120000.00
    assert updated["name"] == "Alice Johnson"

    # Duplicate email on update should return 409
    res_dup = client.put(
        f"/employees/{emp1['id']}",
        json={"email": emp2["email"]},
    )
    assert res_dup.status_code == 409

    # Empty body should fail validation
    res_empty = client.put(f"/employees/{emp1['id']}", json={})
    assert res_empty.status_code == 422

    # Explicit null field should fail validation
    res_null = client.put(f"/employees/{emp1['id']}", json={"name": None})
    assert res_null.status_code == 422

    # Nonexistent ID should return 404
    res_missing = client.put("/employees/9999", json={"name": "Ghost"})
    assert res_missing.status_code == 404


def test_delete_employee_success_and_not_found(client: TestClient) -> None:
    emp = client.post("/employees", json=_sample_employee()).json()
    emp_id = emp["id"]

    res_delete = client.delete(f"/employees/{emp_id}")
    assert res_delete.status_code == 200
    assert res_delete.json()["id"] == emp_id

    res_get = client.get(f"/employees/{emp_id}")
    assert res_get.status_code == 404

    res_delete_again = client.delete(f"/employees/{emp_id}")
    assert res_delete_again.status_code == 404


def test_export_employees_csv(client: TestClient) -> None:
    client.post(
        "/employees",
        json=_sample_employee(name="Alice", email="alice@company.com", department="Engineering"),
    )
    client.post(
        "/employees",
        json=_sample_employee(name="Bob", email="bob@company.com", department="HR", designation="Recruiter"),
    )

    res_all = client.get("/employees/export")
    assert res_all.status_code == 200
    assert res_all.headers["content-type"].startswith("text/csv")
    assert 'filename="employees.csv"' in res_all.headers["content-disposition"]

    rows = list(csv.reader(io.StringIO(res_all.text)))
    assert rows[0] == [
        "id",
        "name",
        "email",
        "department",
        "designation",
        "salary",
        "joining_date",
        "created_at",
        "updated_at",
    ]
    assert len(rows) == 3
    assert rows[1][1] == "Alice"
    assert rows[2][1] == "Bob"

    # Filtered CSV export
    res_filtered = client.get("/employees/export?department=HR")
    assert res_filtered.status_code == 200
    filtered_rows = list(csv.reader(io.StringIO(res_filtered.text)))
    assert len(filtered_rows) == 2
    assert filtered_rows[1][1] == "Bob"


def test_database_connection_failure_on_employee_endpoints(failing_db_client: TestClient) -> None:
    res_list = failing_db_client.get("/employees")
    assert res_list.status_code == 503
    assert "unavailable" in res_list.json()["detail"].lower()

    res_create = failing_db_client.post("/employees", json=_sample_employee())
    assert res_create.status_code == 503
