"""Tests for medicines, prescriptions, and duplicate-safe reminder generation."""

from datetime import date, timedelta

from fastapi.testclient import TestClient


def test_medicine_and_prescription_crud(client: TestClient, patient_user: dict, second_patient_user: dict):
    # Create medicine
    med_res = client.post(
        "/api/medicines",
        headers=patient_user["headers"],
        json={"name": "Metformin", "type": "tablet", "instructions": "Take with breakfast."},
    )
    assert med_res.status_code == 201
    med_id = med_res.json()["id"]

    # Another patient cannot view or delete it
    other_get = client.get(f"/api/medicines/{med_id}", headers=second_patient_user["headers"])
    assert other_get.status_code == 404

    # Update medicine
    upd_res = client.put(
        f"/api/medicines/{med_id}",
        headers=patient_user["headers"],
        json={"instructions": "Take with water after meals."},
    )
    assert upd_res.status_code == 200
    assert upd_res.json()["instructions"] == "Take with water after meals."

    # Create prescription -> generates reminders
    today = date.today()
    rx_res = client.post(
        "/api/prescriptions",
        headers=patient_user["headers"],
        json={
            "medicine_id": med_id,
            "dosage": "500 mg",
            "frequency": "Twice daily",
            "schedule_type": "daily",
            "scheduled_times": ["08:00", "20:00"],
            "days_of_week": [],
            "start_date": str(today),
            "end_date": str(today + timedelta(days=2)),
            "notes": "Monitor blood sugar",
            "status": "active",
        },
    )
    assert rx_res.status_code == 201
    rx_id = rx_res.json()["id"]

    rems_res = client.get("/api/reminders", headers=patient_user["headers"])
    assert rems_res.status_code == 200
    rems = rems_res.json()
    assert len(rems) == 6  # 3 days * 2 times/day

    # Updating prescription should not duplicate existing reminders
    rx_upd = client.put(
        f"/api/prescriptions/{rx_id}",
        headers=patient_user["headers"],
        json={"notes": "Updated note"},
    )
    assert rx_upd.status_code == 200
    rems_after = client.get("/api/reminders", headers=patient_user["headers"]).json()
    assert len(rems_after) == 6

    # Delete medicine cascades cleanly
    del_res = client.delete(f"/api/medicines/{med_id}", headers=patient_user["headers"])
    assert del_res.status_code == 200
    assert client.get("/api/prescriptions", headers=patient_user["headers"]).json() == []
