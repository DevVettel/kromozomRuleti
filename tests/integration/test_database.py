import traceback
from pathlib import Path

import pytest
from sqlalchemy import text

from app.db.session import Database


def test_file_sqlite_isolates_transactions_between_connections(tmp_path: Path) -> None:
    database = Database(f"sqlite:///{tmp_path / 'local.sqlite3'}")
    try:
        with database.engine.begin() as connection:
            connection.execute(text("CREATE TABLE records (value INTEGER NOT NULL)"))

        with database.engine.begin() as writer:
            writer.execute(text("INSERT INTO records (value) VALUES (1)"))
            with database.engine.connect() as reader:
                assert reader.scalar(text("SELECT COUNT(*) FROM records")) == 0

        with database.engine.connect() as reader:
            assert reader.scalar(text("SELECT COUNT(*) FROM records")) == 1
    finally:
        database.dispose()


@pytest.mark.parametrize(
    "url",
    [
        "postgresql://db.invalid:private-marker/example",
        "DATABASE_URL=postgresql://user:private-marker@db.invalid/example",
    ],
)
def test_invalid_database_url_keeps_credentials_out_of_traceback(url: str) -> None:
    with pytest.raises(ValueError, match="DATABASE_URL geçersiz") as error:
        Database(url)
    rendered = "".join(traceback.format_exception(error.value))
    assert "private-marker" not in rendered
    assert "db.invalid" not in rendered


def test_postgresql_url_keeps_driver_and_tls_settings() -> None:
    database = Database(
        "postgresql://user@example.invalid/db?sslmode=require&channel_binding=require"
    )
    try:
        url = database.engine.url
        assert url.drivername == "postgresql+psycopg"
        assert url.query == {"sslmode": "require", "channel_binding": "require"}
    finally:
        database.dispose()
