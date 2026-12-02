"""Tests for caregiver-patient authorization boundaries."""

from fastapi.testclient import TestClient


def test_caregiver_authorization_boundaries(
    client: TestClient,
    patient_user: dict,
    second_patient_user: dict,
    caregiver_user: dict,
):
    patient_id = str(patient_user["patient"].id)
    other_patient_id = str(second_patient_user["patient"].id)

    # Caregiver cannot read unlinked patient
    res = client.get(f"/api/patients/{patient_id}", headers=caregiver_user["headers"])
    assert res.status_code == 403

    # Caregiver requests link -> starts as pending
    link_res = client.post(
        "/api/caregivers/link-patient",
        headers=caregiver_user["headers"],
        json={"patient_email": patient_user["profile"].email, "relationship": "Daughter"},
    )
    assert link_res.status_code == 201
    link_id = link_res.json()["id"]
    assert link_res.json()["status"] == "pending"

    # Duplicate request rejected
    dup_res = client.post(
        "/api/caregivers/link-patient",
        headers=caregiver_user["headers"],
        json={"patient_email": patient_user["profile"].email, "relationship": "Daughter"},
    )
    assert dup_res.status_code == 409

    # Pending link still does NOT grant access to patient's records
    pending_access = client.get(f"/api/medicines?patient_id={patient_id}", headers=caregiver_user["headers"])
    assert pending_access.status_code == 403

    # Patient approves the link
    approve_res = client.put(
        f"/api/patients/me/caregiver-links/{link_id}",
        headers=patient_user["headers"],
        json={"status": "accepted"},
    )
    assert approve_res.status_code == 200
    assert approve_res.json()["status"] == "accepted"

    # Caregiver can now read patient details & analytics
    ok_res = client.get(f"/api/patients/{patient_id}", headers=caregiver_user["headers"])
    assert ok_res.status_code == 200
    assert ok_res.json()["full_name"] == "Eleanor Vance"

    # Caregiver STILL cannot mutate patient medicines
    write_attempt = client.post(
        "/api/medicines",
        headers=caregiver_user["headers"],
        json={"name": "Unauthorized", "type": "tablet", "instructions": ""},
    )
    assert write_attempt.status_code == 403

    # Caregiver cannot access unlinked second patient
    other_res = client.get(f"/api/patients/{other_patient_id}", headers=caregiver_user["headers"])
    assert other_res.status_code == 403

    # Caregiver revokes link
    del_res = client.delete(f"/api/caregivers/link-patient/{patient_id}", headers=caregiver_user["headers"])
    assert del_res.status_code == 200
    revoked_access = client.get(f"/api/patients/{patient_id}", headers=caregiver_user["headers"])
    assert revoked_access.status_code == 403
