
import ctypes
import os
import shutil
import stat
import string

from pathlib import Path
from ctypes import wintypes
from app import database, file_service
from app.config import BASE_DIR


DRIVE_REMOVABLE = 2

kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)

kernel32.GetDriveTypeW.argtypes = [wintypes.LPCWSTR]
kernel32.GetDriveTypeW.restype = wintypes.UINT


def volume_info(drive):
    label = ctypes.create_unicode_buffer(261)
    serial = wintypes.DWORD()

    result = kernel32.GetVolumeInformationW(
        ctypes.c_wchar_p(drive),
        label,
        len(label),
        ctypes.byref(serial),
        None,
        None,
        None,
        0
    )

    if not result:
        raise OSError("Não foi possível identificar a unidade.")

    return label.value or "Sem nome", serial.value


def list_removable_drives():
    drives = []

    for letter in string.ascii_uppercase:
        drive = f"{letter}:\\"

        if kernel32.GetDriveTypeW(drive) != DRIVE_REMOVABLE:
            continue

        try:
            label, serial = volume_info(drive)
            usage = shutil.disk_usage(drive)

            drives.append({
                "path": drive,
                "label": label,
                "serial": serial,
                "total": usage.total,
                "free": usage.free
            })

        except OSError:
            continue

    return drives


def validate_drive(drive, serial):
    allowed = [
        f"{letter}:\\" for letter in string.ascii_uppercase
    ]

    if drive not in allowed:
        raise ValueError("Unidade inválida.")

    if kernel32.GetDriveTypeW(drive) != DRIVE_REMOVABLE:
        raise ValueError("A unidade não é removível.")

    _, current_serial = volume_info(drive)

    if current_serial != serial:
        raise ValueError("O dispositivo foi substituído.")

    protected = [
        Path(BASE_DIR).resolve(),
        Path(__file__).resolve(),
        Path(os.environ.get("SystemRoot", "C:\\Windows")).resolve()
    ]

    for path in protected:
        if path.drive.upper() == Path(drive).drive.upper():
            raise ValueError("Esta unidade está protegida.")

    return Path(drive)


def is_reparse_point(path):
    info = path.lstat()

    return bool(
        getattr(info, "st_file_attributes", 0)
        & stat.FILE_ATTRIBUTE_REPARSE_POINT
    )


def inspect_folder(folder):
    for item in folder.iterdir():
        if is_reparse_point(item):
            raise ValueError(
                f"Link ou pasta especial encontrada: {item}"
            )

        if item.is_dir():
            inspect_folder(item)


def prepare_drive(drive, serial, file_ids):
    root = validate_drive(drive, serial)

    if not file_ids:
        raise ValueError("Nenhum arquivo selecionado.")

    files = database.list_files()

    selected = [
        file for file in files
        if str(file["id"]) in file_ids
    ]

    if len(selected) != len(set(file_ids)):
        raise ValueError("Alguns arquivos não foram encontrados.")

    names = set()
    total_size = 0

    # Verifica os arquivos antes de apagar o pendrive
    for file in selected:
        source = Path(file["storage_path"])
        name = file["name"]

        if Path(name).name != name:
            raise ValueError("Nome de arquivo inválido.")

        if Path(name).suffix.lower() != ".dst":
            raise ValueError("Arquivo não permitido.")

        if name.casefold() in names:
            raise ValueError(
                f"Existem arquivos com nomes iguais: {name}"
            )

        names.add(name.casefold())

        if not source.is_file():
            raise FileNotFoundError(name)

        if file_service.calculate_hash(source) != file["sha256"]:
            raise IOError(f"Arquivo corrompido: {name}")

        total_size += source.stat().st_size

    if total_size > shutil.disk_usage(root).total:
        raise ValueError("Capacidade insuficiente no pendrive.")

    # Preserva pastas reservadas do Windows
    protected_folders = {
        "system volume information",
        "$recycle.bin"
    }

    items = [
        item for item in root.iterdir()
        if item.name.casefold() not in protected_folders
    ]

    # Verificação preventiva de links e pastas especiais
    for item in items:
        if is_reparse_point(item):
            raise ValueError(f"Item especial encontrado: {item}")

        if item.is_dir():
            inspect_folder(item)

    # Limpeza da unidade
    for item in items:
        validate_drive(drive, serial)

        if item.is_dir():
            shutil.rmtree(item)
        else:
            item.unlink()

    # Verifica o espaço disponível após a limpeza
    if total_size > shutil.disk_usage(root).free:
        raise ValueError("Espaço disponível insuficiente.")

    # Copia os arquivos selecionados
    copied = 0

    for file in selected:
        validate_drive(drive, serial)

        source = Path(file["storage_path"])
        destination = root / file["name"]

        if destination.exists():
            raise FileExistsError(destination)

        shutil.copy2(source, destination)

        if file_service.calculate_hash(destination) != file["sha256"]:
            raise IOError(
                f"Falha na verificação: {file['name']}"
            )

        database.add_history(
            file["id"],
            file["name"],
            "EXPORTAÇÃO USB"
        )

        copied += 1

    return copied
