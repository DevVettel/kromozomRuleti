from pathlib import Path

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
