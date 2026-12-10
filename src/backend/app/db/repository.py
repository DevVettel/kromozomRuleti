"""Soyağacı kaydetme, getirme, güncelleme ve silme.

Router SQL bilmez; burası `core.models.Pedigree` ile tablo satırları arasında çeviri yapar.
Kaydedilen soyağacının yapısal olarak geçerli olduğu varsayılır (`validate.ensure_valid`
API katmanında çağrılır); bu sayede her bireyin ya iki ebeveyni vardır ya hiç yoktur.
"""

import secrets
import uuid
from collections.abc import Sequence
from datetime import UTC, datetime
from typing import Any

from pydantic import BaseModel, ConfigDict
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.core.models import AnalysisParams, Individual, Pedigree, Phenotype, Sex
from app.db.tables import AnalysisRunRow, IndividualRow, PedigreeRow, utcnow

# 9 rastgele bayt → 12 karakterlik URL-güvenli slug (72 bit; tahmin edilemez).
_SLUG_BYTES = 9


class StoredPedigree(BaseModel):
    model_config = ConfigDict(frozen=True)

    slug: str
    title: str
    description: str
    pedigree: Pedigree
    created_at: datetime
    updated_at: datetime


def create_pedigree(
    session: Session, title: str, description: str, pedigree: Pedigree
) -> StoredPedigree:
    row = PedigreeRow(
        slug=secrets.token_urlsafe(_SLUG_BYTES),
        title=title,
        description=description,
        allele_freq=pedigree.params.allele_freq,
        penetrance=pedigree.params.penetrance,
    )
    session.add(row)
    session.flush()
    individuals = _insert_individuals(session, row.id, pedigree)
    return _stored(row, individuals)


def get_pedigree(session: Session, slug: str) -> StoredPedigree | None:
    row = _find(session, slug)
    if row is None:
        return None
    rows = session.scalars(
        select(IndividualRow)
        .where(IndividualRow.pedigree_id == row.id)
        .order_by(IndividualRow.sort_order)
    ).all()
    return _stored(row, _to_individuals(rows))


def update_pedigree(
    session: Session, slug: str, title: str, description: str, pedigree: Pedigree
) -> StoredPedigree | None:
    row = _find(session, slug)
    if row is None:
        return None
    row.title = title
    row.description = description
    row.allele_freq = pedigree.params.allele_freq
    row.penetrance = pedigree.params.penetrance
    # Yalnızca bireyler değişmiş olabilir; onupdate satır değişmezse tetiklenmez.
    row.updated_at = utcnow()
    # Bireyler tek DELETE ile silinir: birbirine (ebeveyn) bağlı satırlar aynı ifadede gider.
    session.execute(delete(IndividualRow).where(IndividualRow.pedigree_id == row.id))
    individuals = _insert_individuals(session, row.id, pedigree)
    return _stored(row, individuals)


def delete_pedigree(session: Session, slug: str) -> bool:
    row = _find(session, slug)
    if row is None:
        return False
    # Bireyler ON DELETE CASCADE ile, analiz kayıtlarının bağlantısı SET NULL ile gider.
    session.delete(row)
    return True


def _find(session: Session, slug: str) -> PedigreeRow | None:
    return session.scalars(select(PedigreeRow).where(PedigreeRow.slug == slug)).one_or_none()


def _insert_individuals(
    session: Session, pedigree_id: uuid.UUID, pedigree: Pedigree
) -> list[Individual]:
    ids = {person.key: uuid.uuid4() for person in pedigree.individuals}
    rows = [
        IndividualRow(
            id=ids[person.key],
            pedigree_id=pedigree_id,
            key=person.key,
            label=person.label,
            sex=person.sex.value,
            phenotype=person.phenotype.value,
            father_id=ids[person.father] if person.father else None,
            mother_id=ids[person.mother] if person.mother else None,
            sort_order=order,
        )
        for order, person in enumerate(pedigree.individuals)
    ]
    # Yabancı anahtar her INSERT'te denetlenir; ebeveyn satırı çocuğundan önce yazılmalı.
    session.add_all(_parents_first(rows))
    session.flush()
    return list(pedigree.individuals)


def _parents_first(rows: list[IndividualRow]) -> list[IndividualRow]:
    by_id = {row.id: row for row in rows}
    placed: set[uuid.UUID] = set()
    ordered: list[IndividualRow] = []

    def place(row: IndividualRow) -> None:
        if row.id in placed:
            return
        for parent in (row.father_id, row.mother_id):
            if parent is not None:
                place(by_id[parent])
        placed.add(row.id)
        ordered.append(row)

    for row in rows:
        place(row)
    return ordered


def _to_individuals(rows: Sequence[IndividualRow]) -> list[Individual]:
    keys = {row.id: row.key for row in rows}
    return [
        Individual(
            key=row.key,
            label=row.label,
            sex=Sex(row.sex),
            phenotype=Phenotype(row.phenotype),
            father=keys[row.father_id] if row.father_id else None,
            mother=keys[row.mother_id] if row.mother_id else None,
        )
        for row in rows
    ]


def _stored(row: PedigreeRow, individuals: list[Individual]) -> StoredPedigree:
    return StoredPedigree(
        slug=row.slug,
        title=row.title,
        description=row.description,
        pedigree=Pedigree(
            individuals=individuals,
            params=AnalysisParams(allele_freq=row.allele_freq, penetrance=row.penetrance),
        ),
        created_at=_aware(row.created_at),
        updated_at=_aware(row.updated_at),
    )


def _aware(moment: datetime) -> datetime:
    # Postgres saat dilimini korur; SQLite (testler) düşürür. Yanıt hep UTC olsun.
    return moment if moment.tzinfo is not None else moment.replace(tzinfo=UTC)


def record_analysis_run(
    session: Session, individual_count: int, duration_ms: int, summary: dict[str, Any]
) -> None:
    """Gözlemlenebilirlik: analizin boyutu, süresi ve sonuç özeti (soyağacının kendisi değil)."""
    session.add(
        AnalysisRunRow(individual_count=individual_count, duration_ms=duration_ms, summary=summary)
    )
