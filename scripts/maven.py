"""Repository-local Maven wrapper shared by the TCK entry points."""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MAVEN = str(ROOT / ('mvnw.cmd' if os.name == 'nt' else 'mvnw'))
