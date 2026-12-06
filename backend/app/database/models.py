"""Modelos ORM — schema-alvo para quando a persistência for implementada.

Ainda não conectados a nenhuma engine. Ver `app/config.py` para `DATABASE_URL`.

Quando a persistência for ativada:
  - criar `app/database/connection.py` com engine/session
  - criar `app/repositories/` com queries
  - gerar migration (Alembic)
  - converter `add_date: str` para `datetime` no parser ou no repositório
"""

from datetime import datetime

from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    """Classe base para todos os modelos."""


class Folder(Base):
    """Representa uma pasta importada do navegador."""

    __tablename__ = "folders"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str]
    add_date: Mapped[str | None]
    last_modified: Mapped[str | None]


class Bookmark(Base):
    """Representa um favorito importado."""

    __tablename__ = "bookmarks"

    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str]
    url: Mapped[str]
    add_date: Mapped[str | None]
    folder_id: Mapped[int | None]


class ImportHistory(Base):
    """Representa o histórico de importações."""

    __tablename__ = "import_history"

    id: Mapped[int] = mapped_column(primary_key=True)
    imported_at: Mapped[datetime]
