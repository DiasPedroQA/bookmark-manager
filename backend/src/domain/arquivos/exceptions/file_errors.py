"""Exceções do domínio de arquivos."""


class DomainError(Exception):
    """Erro base da camada de domínio."""


class InvalidPath(DomainError):  # noqa: N818
    """Caminho malformado."""


class PathTraversal(DomainError):  # noqa: N818
    """Tentativa de sair da raiz do sandbox."""


class FileNotFound(DomainError):  # noqa: N818
    """Caminho não existe."""


class AccessDenied(DomainError):  # noqa: N818
    """Permissão negada."""


class NotADirectory(DomainError):  # noqa: N818
    """Era esperado um diretório."""


class IsADirectory(DomainError):  # noqa: N818
    """Era esperado um arquivo."""


class SymlinkEscape(DomainError):  # noqa: N818
    """Symlink aponta para fora da raiz."""
