"""Veritabanı bağlantısı: motor, oturum ve tablo oluşturma.

Göç aracı (Alembic) kullanılmıyor: şema küçük ve henüz canlıda korunacak veri yok;
tablolar `create_all` ile oluşturulur (var olanlara dokunulmaz). Bu, açılışta ve —açılışta
veritabanı uykudaysa— ilk oturumda bir kez denenir.
"""

from collections.abc import Iterator
from contextlib import contextmanager
from typing import Any

from sqlalchemy import Engine, create_engine, event, text
from sqlalchemy.engine import make_url
from sqlalchemy.exc import ArgumentError
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.db.tables import Base

# Neon/Render bağlantı dizeleri sürücü belirtmez; SQLAlchemy'nin varsayılanı psycopg2'dir.
_DRIVERLESS_SCHEMES = ("postgres://", "postgresql://")


def normalize_url(url: str) -> str:
    """`postgresql://…` → `postgresql+psycopg://…` (kurulu sürücü psycopg 3)."""
    for scheme in _DRIVERLESS_SCHEMES:
        if url.startswith(scheme):
            return "postgresql+psycopg://" + url[len(scheme) :]
    return url


class Database:
    def __init__(self, url: str) -> None:
        url = normalize_url(url)
        try:
            self.engine = _create_engine(url)
        except (ArgumentError, ValueError, OverflowError):
            # Hatalı port gibi alanlarda sürücü hata iletisine parolanın kendisini yazabilir.
            raise ValueError(
                "DATABASE_URL geçersiz. Bağlantı adresini ve port numarasını kontrol edin."
            ) from None
        self._sessions = sessionmaker(self.engine, expire_on_commit=False)
        self._tables_ready = False

    def create_tables(self) -> None:
        Base.metadata.create_all(self.engine)
        self._tables_ready = True

    def drop_tables(self) -> None:
        Base.metadata.drop_all(self.engine)
        self._tables_ready = False

    def ping(self) -> None:
        """Veritabanına ulaşılamıyorsa SQLAlchemy istisnası fırlatır."""
        with self.engine.connect() as connection:
            connection.execute(text("SELECT 1"))

    @contextmanager
    def session(self) -> Iterator[Session]:
        """İş bitince commit, hata olursa rollback eden oturum."""
        if not self._tables_ready:
            self.create_tables()
        with self._sessions() as session, session.begin():
            yield session

    def dispose(self) -> None:
        self.engine.dispose()


def _create_engine(url: str) -> Engine:
    kwargs: dict[str, Any] = {"pool_pre_ping": True}
    database_url = make_url(url)
    if database_url.get_backend_name() == "sqlite":
        # Bellek içi test veritabanı tek bağlantıda yaşar. Dosyalı SQLite oturumları
        # kendi bağlantılarını kullanır, böylece eşzamanlı işlemler birbirini geri almaz.
        if database_url.database in (None, "", ":memory:"):
            kwargs.update(connect_args={"check_same_thread": False}, poolclass=StaticPool)
        engine = create_engine(url, **kwargs)
        event.listen(engine, "connect", _enable_sqlite_foreign_keys)
        return engine
    # Uyuyan ya da erişilemeyen bir veritabanı /health'i dakikalarca bekletmesin.
    kwargs["connect_args"] = {"connect_timeout": 5}
    return create_engine(url, **kwargs)


def _enable_sqlite_foreign_keys(dbapi_connection: Any, _record: Any) -> None:
    # SQLite yabancı anahtarları (ve ON DELETE CASCADE'i) varsayılan olarak denetlemez.
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()
