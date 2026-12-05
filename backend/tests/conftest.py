"""Arquivo de configuração do pytest."""

import sys
from pathlib import Path

ROOT: Path = Path(__file__).resolve().parent.parent

if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
