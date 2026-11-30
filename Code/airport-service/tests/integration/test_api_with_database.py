"""
Integrationstest über alle Schichten des Flughafenservice: HTTP → Service → SQL-Repository → Datenbank.

Im Unterschied zu den Unit Tests wird hier kein In-Memory-Repository verwendet.
In der CI (P3) läuft der Test gegen PostgreSQL (``TEST_DATABASE_URL``), lokal ohne
Variable gegen eine temporäre SQLite-Datei.

@see <a href="https://github.com/SilvanHahnTBZ/M324-devops-gruppenprojekt-G1/issues/15">P3 #15</a>
@since 0.1.0
"""

import os

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine

from app.main import create_app
from app.repository import SqlAlchemyAirportRepository, metadata

pytestmark = pytest.mark.integration


@pytest.fixture
def db_client(tmp_path):
    """
    Liefert einen Testclient, dessen App in eine echte, leere Datenbank schreibt.

    @param tmp_path temporärer Ordner für die SQLite-Datei (nur lokal)
    @return {@code TestClient} mit {@code SqlAlchemyAirportRepository}
    """
    engine = create_engine(os.getenv("TEST_DATABASE_URL", f"sqlite:///{tmp_path / 'api.db'}"))
    metadata.drop_all(engine)
    repository = SqlAlchemyAirportRepository(engine)
    repository.create_schema()
    with TestClient(create_app(repository=repository)) as client:
        yield client
    metadata.drop_all(engine)
    engine.dispose()


def test_created_airport_is_returned_by_list_endpoint(db_client):
    """
    Ein über die API erfasster Flughafen wird aus der Datenbank wieder ausgelesen.

    Given eine leere Datenbank
    When POST /airports (ZRH) und danach GET /airports aufgerufen werden
    Then antwortet POST mit 201 und GET liefert genau diesen Flughafen mit derselben ID.

    @param db_client Testclient mit echter Datenbank
    @expected 201, danach 200 mit count = 1 und identischer ID
    """
    created = db_client.post("/airports", json={"name": "Flughafen Zürich", "code": "zrh", "capacity": 85000})

    listed = db_client.get("/airports")

    assert created.status_code == 201
    assert listed.status_code == 200
    body = listed.json()
    assert body["count"] == 1
    assert body["items"][0]["id"] == created.json()["id"]
    assert body["items"][0]["code"] == "ZRH"


def test_duplicate_code_returns_409_from_database_constraint(db_client):
    """
    Ein doppeltes Kürzel wird über den UNIQUE-Constraint der Datenbank erkannt und als 409 gemeldet.

    Given ein über die API erfasster Flughafen ZRH
    When derselbe Code ein zweites Mal erfasst wird
    Then antwortet die API mit 409 und es bleibt bei einem Eintrag.

    @param db_client Testclient mit echter Datenbank
    @expected 409, Fehlerfeld code, count bleibt 1
    """
    payload = {"name": "Flughafen Zürich", "code": "ZRH", "capacity": 85000}
    db_client.post("/airports", json=payload)

    response = db_client.post("/airports", json=payload)

    assert response.status_code == 409
    assert response.json()["errors"][0]["field"] == "code"
    assert db_client.get("/airports").json()["count"] == 1
