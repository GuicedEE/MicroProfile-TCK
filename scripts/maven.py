"""Repository-local Maven wrapper shared by the TCK entry points."""
import json
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MAVEN = str(ROOT / ('mvnw.cmd' if os.name == 'nt' else 'mvnw'))

CDI_SUITES = frozenset(json.loads((ROOT / 'cdi-suites.json').read_text(encoding='utf-8')))
