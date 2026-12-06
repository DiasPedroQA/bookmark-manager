"""Fixtures e configuração compartilhada do pytest.

O caminho de importação do pacote `backend` é resolvido por
`[tool.pytest.ini_options] pythonpath = [".."]` no `pyproject.toml`.
"""

import sys
from pathlib import Path

ROOT: Path = Path(__file__).resolve().parent.parent

if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
