
from pathlib import Path
import os

APP_NAME = "Analise Raio X"

BASE_DIR = Path(
    os.environ.get("LOCALAPPDATA", Path.home())
) / "PortaLinha"

DATABASE_DIR = BASE_DIR / "database"
STORAGE_DIR = BASE_DIR / "storage"

DATABASE_PATH = DATABASE_DIR / "arquivos.db"

DATABASE_DIR.mkdir(parents=True, exist_ok=True)
STORAGE_DIR.mkdir(parents=True, exist_ok=True)
