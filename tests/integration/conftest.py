"""Entegrasyon testleri gerçek bir veritabanıyla çalışır.

`TEST_DATABASE_URL` verilmişse (CI'daki Postgres servisi) o kullanılır ve her testten önce
tablolar sıfırlanır; verilmemişse her test kendi bellek içi SQLite veritabanını alır.
"""

import os
from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.db.session import Database
from app.main import create_app

TEST_DATABASE_URL = os.environ.get("TEST_DATABASE_URL", "sqlite+pysqlite:///:memory:")


def make_client(database_url: str | None = TEST_DATABASE_URL) -> TestClient:
    return TestClient(create_app(Settings(database_url=database_url)))


@pytest.fixture
def client() -> Iterator[TestClient]:
    test_client = make_client()
    database: Database = test_client.app.state.database  # type: ignore[attr-defined]
    database.drop_tables()
    database.create_tables()
    yield test_client
    database.dispose()


@pytest.fixture
def client_without_database() -> TestClient:
    return make_client(None)
