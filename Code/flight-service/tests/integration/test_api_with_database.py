"""
Integrationstest über alle Schichten des Flugservice: HTTP → Service → SQL-Repository → Datenbank.

Der Flughafenservice wird hier noch simuliert (``FakeAirportClient``); das echte
Zusammenspiel beider Dienste prüft der E2E-Test in ``Code/e2e``.
In der CI läuft der Test gegen PostgreSQL (``TEST_DATABASE_URL``), lokal gegen SQLite.

@see <a href="https://github.com/SilvanHahnTBZ/M324-devops-gruppenprojekt-G1/issues/15">P3 #15</a>
@since 0.1.0
"""

import os

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, func, select

from app.main import create_app
from app.repository import SqlAlchemyFlightRepository, flights_table, metadata
from tests.conftest import FakeAirportClient

pytestmark = pytest.mark.integration


@pytest.fixture
def engine(tmp_path):
    """
    Liefert eine Verbindung zu einer leeren Testdatenbank.

    @param tmp_path temporärer Ordner für die SQLite-Datei (nur lokal)
    @return SQLAlchemy-Engine
    """
    engine = create_engine(os.getenv("TEST_DATABASE_URL", f"sqlite:///{tmp_path / 'api.db'}"))
    metadata.drop_all(engine)
    yield engine
    metadata.drop_all(engine)
    engine.dispose()


def _count(engine) -> int:
    with engine.connect() as conn:
        return conn.execute(select(func.count()).select_from(flights_table)).scalar_one()


def test_valid_flight_is_stored_in_database(engine, valid_flight):
    """
    Ein gültiger Flug wird über die API erfasst und landet in der Datenbank.

    Given eine leere Datenbank und ein Flughafenservice, der ZRH und GVA kennt
    When POST /flights mit ZRH → GVA aufgerufen wird
    Then antwortet die API mit 201 und die Tabelle enthält genau eine Zeile.

    @param engine       Verbindung zur Testdatenbank
    @param valid_flight gültige Eingabe aus conftest
    @expected 201 und eine gespeicherte Zeile
    """
    repository = SqlAlchemyFlightRepository(engine)
    repository.create_schema()
    with TestClient(create_app(repository=repository, airport_client=FakeAirportClient())) as client:
        response = client.post("/flights", json=valid_flight)

    assert response.status_code == 201
    assert _count(engine) == 1


def test_unknown_airport_writes_nothing_to_database(engine, valid_flight):
    """
    Bei einem unbekannten Flughafen wird nichts in die Datenbank geschrieben.

    Given ein Flughafenservice, der GVA nicht kennt
    When POST /flights mit Ziel GVA aufgerufen wird
    Then antwortet die API mit 422 und die Tabelle bleibt leer.

    @param engine       Verbindung zur Testdatenbank
    @param valid_flight gültige Eingabe aus conftest
    @expected 422 und 0 Zeilen
    """
    repository = SqlAlchemyFlightRepository(engine)
    repository.create_schema()
    fake = FakeAirportClient(codes={"ZRH"})
    with TestClient(create_app(repository=repository, airport_client=fake)) as client:
        response = client.post("/flights", json=valid_flight)

    assert response.status_code == 422
    assert _count(engine) == 0
