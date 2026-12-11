"""Schemas Pydantic do endpoint de arquivos."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict

from src.application.arquivos.dtos.directory_listing_dto import DirectoryListingDTO


class FileInfoSchema(BaseModel):
    """Formato público de uma entrada de diretório."""

    model_config = ConfigDict(frozen=True, from_attributes=False)

    name: str
    relative_path: str
    size_bytes: int
    is_dir: bool
    is_symlink: bool
    modified_at_iso: str


class DirectoryListingSchema(BaseModel):
    """Formato público da listagem de diretório."""

    model_config = ConfigDict(frozen=True, from_attributes=False)

    path: str
    entries: list[FileInfoSchema]
    total: int

    @classmethod
    def from_dto(cls, dto: DirectoryListingDTO) -> DirectoryListingSchema:
        """Converte o DTO puro em resposta Pydantic."""
        return cls(
            path=dto.path,
            entries=[
                FileInfoSchema(
                    name=entry.name,
                    relative_path=entry.relative_path,
                    size_bytes=entry.size_bytes,
                    is_dir=entry.is_dir,
                    is_symlink=entry.is_symlink,
                    modified_at_iso=entry.modified_at_iso,
                )
                for entry in dto.entries
            ],
            total=dto.total,
        )
