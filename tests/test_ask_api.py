import pytest
from fastapi.testclient import TestClient
from backend.app import main as nexus_main


client = TestClient(nexus_main.app)

CSV_DATA = (
    b"Product,Quantity,Price,Region\n"
    b"Laptop,2,50000,Mumbai\n"
    b"Mouse,5,1000,Pune\n"
    b"Laptop,1,50000,Mumbai\n"
)


@pytest.fixture(autouse=True)
def disable_external_ai(monkeypatch):
    # Keep API tests independent of an OpenAI API key.
    monkeypatch.setattr(nexus_main, "get_ai_client", lambda: None)


def upload_csv(question):
    return client.post(
        "/ask",
        files={
            "file": ("sales.csv", CSV_DATA, "text/csv")
        },
        data={"question": question},
    )


def test_ask_dataset_summary():
    response = upload_csv("Summarize this dataset")

    assert response.status_code == 200

    data = response.json()

    assert data["project"] == "NEXUS AI"
    assert data["status"] == "Success"
    assert data["result"]["total_rows"] == 3
    assert data["result"]["total_columns"] == 4


def test_ask_highest_revenue_by_region():
    response = upload_csv(
        "Which region generated the highest revenue?"
    )

    assert response.status_code == 200

    data = response.json()

    assert data["result"]["top_category"] == "Mumbai"
    assert data["result"]["value"] == 150000.0
    assert data["engine"] == "python"


def test_ask_missing_values():
    response = upload_csv("How many missing values?")

    assert response.status_code == 200

    data = response.json()

    assert data["result"]["missing_values"] == 0


def test_ask_duplicate_rows():
    response = upload_csv("How many duplicate rows?")

    assert response.status_code == 200

    data = response.json()

    assert data["result"]["duplicate_rows"] == 0


def test_ask_rejects_blank_question():
    response = upload_csv("   ")

    assert response.status_code == 400
    assert response.json()["detail"] == "Please enter a question."
from io import BytesIO

import pandas as pd


def test_ask_rejects_unsupported_file():
    response = client.post(
        "/ask",
        files={
            "file": ("sales.txt", b"some text", "text/plain")
        },
        data={"question": "Summarize this dataset"},
    )

    assert response.status_code == 400
    assert response.json()["detail"] == (
        "Only CSV and XLSX files are supported."
    )


def test_ask_rejects_empty_csv():
    response = client.post(
        "/ask",
        files={
            "file": ("empty.csv", b"", "text/csv")
        },
        data={"question": "Summarize this dataset"},
    )

    assert response.status_code == 400


def test_ask_supports_excel_upload():
    buffer = BytesIO()

    pd.DataFrame({
        "Product": ["Laptop", "Mouse"],
        "Quantity": [2, 5],
        "Price": [50000, 1000],
        "Region": ["Mumbai", "Pune"],
    }).to_excel(buffer, index=False)

    response = client.post(
        "/ask",
        files={
            "file": (
                "sales.xlsx",
                buffer.getvalue(),
                "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            )
        },
        data={"question": "Summarize this dataset"},
    )

    assert response.status_code == 200
    assert response.json()["result"]["total_rows"] == 2


def test_ask_unsupported_question_returns_fallback():
    response = upload_csv(
        "What will be the weather on Mars tomorrow?"
    )

    assert response.status_code == 200

    data = response.json()

    assert data["status"] == "Success"
    assert data["result"] == {}
    assert "could not understand" in data["answer"].lower()

def test_root_endpoint_health():
    response = client.get('/')
    assert response.status_code == 200
    data = response.json()
    assert data['project'] == 'NEXUS AI'
    assert data['version'] == '1.2.0'
    assert data['status'] == 'Backend is running successfully'

def test_ai_status_endpoint():
    response = client.get('/ai-status')
    assert response.status_code == 200
    data = response.json()
    assert data['provider'] == 'OpenAI'
    assert data['enabled'] is False
    assert 'Python analytics remains available' in data['fallback']
