
import hashlib
import os
import shutil
import uuid

from pathlib import Path

from app.config import STORAGE_DIR
from app import database


def calculate_hash(file_path):
    sha256 = hashlib.sha256()

    with open(file_path, "rb") as file:
        for chunk in iter(lambda: file.read(1024 * 1024), b""):
            sha256.update(chunk)

    return sha256.hexdigest()


def validate_file(file_path):
    path = Path(file_path)

    if not path.is_file():
        raise ValueError("O arquivo selecionado não existe.")

    if path.suffix.lower() != ".dcm":
        raise ValueError("Somente arquivos com extensão .DCM são permitidos.")

    return path


def import_file(file_path):
    source = validate_file(file_path)

    file_hash = calculate_hash(source)

    # Impede arquivos com conteúdo duplicado
    existing = database.find_file_by_hash(file_hash)

    if existing:
        raise ValueError(
            f"Este arquivo já está cadastrado como: {existing['name']}"
        )

    file_size = source.stat().st_size

    # Cada arquivo recebe um identificador próprio
    file_id = uuid.uuid4().hex
    destination_dir = STORAGE_DIR / file_hash[:2]
    destination_dir.mkdir(parents=True, exist_ok=True)

    destination = destination_dir / f"{file_id}.dcm"
    temporary = destination.with_suffix(".tmp")

    try:
        shutil.copy2(source, temporary)

        # Confere se a cópia ficou íntegra
        if calculate_hash(temporary) != file_hash:
            raise IOError("Falha na verificação do arquivo copiado.")

        os.replace(temporary, destination)

        try:
            database.add_file(
                name=source.name,
                size=file_size,
                sha256=file_hash,
                storage_path=str(destination)
            )
        except Exception:
            destination.unlink(missing_ok=True)
            raise

        database.add_history(None, source.name, "IMPORTAÇÃO")

        return True

    finally:
        temporary.unlink(missing_ok=True)


def export_file(file_id, destination_folder):
    files = database.list_files()

    selected = next(
        (item for item in files if item["id"] == file_id),
        None
    )

    if not selected:
        raise ValueError("Arquivo não encontrado no banco de dados.")

    source = Path(selected["storage_path"])

    if not source.is_file():
        raise FileNotFoundError("O arquivo armazenado não foi encontrado.")

    destination_folder = Path(destination_folder)
    destination_folder.mkdir(parents=True, exist_ok=True)

    destination = destination_folder / selected["name"]

    # Evita sobrescrever um arquivo que já existe no destino
    if destination.exists():
        raise FileExistsError(
            f"Já existe um arquivo chamado {selected['name']} nessa pasta."
        )

    temporary = destination.with_name(
        f".{destination.name}.{uuid.uuid4().hex}.tmp"
    )

    try:
        shutil.copy2(source, temporary)

        if calculate_hash(temporary) != selected["sha256"]:
            raise IOError("O arquivo exportado não passou na verificação.")

        os.replace(temporary, destination)

        database.add_history(
            file_id,
            selected["name"],
            "EXPORTAÇÃO"
        )

        return destination

    finally:
        temporary.unlink(missing_ok=True)
