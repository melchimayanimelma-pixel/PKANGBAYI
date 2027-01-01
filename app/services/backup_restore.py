"""Encrypted, portable backup and restore for the local database and document vault.

The archive is encrypted with an Argon2id-derived AES-256-GCM key. The document
data key is re-protected with the current Windows profile during restoration.
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import sqlite3
import tempfile
import zipfile
from pathlib import Path, PurePosixPath
from uuid import uuid4

from argon2.low_level import Type, hash_secret_raw
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from app.services.secure_document_storage import SecureDocumentStorage, _dpapi_protect

_MAGIC = b"PKBACKUP1"
_SALT_SIZE = 16
_NONCE_SIZE = 12
_MIN_PASSPHRASE = 12
_MAX_BACKUP_BYTES = 2 * 1024 * 1024 * 1024
_MAX_ARCHIVE_FILES = 50_000
_MAX_UNPACKED_BYTES = 3 * 1024 * 1024 * 1024


class BackupError(ValueError):
    """Backup could not be safely created or restored."""


def _resolve_without_symlinks(value: str | Path, label: str) -> Path:
    """Reject symbolic links in the selected path before resolving it.

    Calling Path.resolve() first would erase evidence that the user selected a
    symlink, potentially redirecting a backup or restore to an unintended target.
    """
    candidate = Path(value).expanduser().absolute()
    for component in (candidate, *candidate.parents):
        if component.is_symlink():
            raise BackupError(f"Le chemin {label} contient un lien symbolique non autorisé.")
    return candidate.resolve()


def _derive(passphrase: str, salt: bytes) -> bytes:
    if not isinstance(passphrase, str) or len(passphrase) < _MIN_PASSPHRASE:
        raise BackupError("Le mot de passe de sauvegarde doit contenir au moins 12 caractères.")
    return hash_secret_raw(
        secret=passphrase.encode("utf-8"), salt=salt, time_cost=3,
        memory_cost=65536, parallelism=2, hash_len=32, type=Type.ID
    )


def _safe_files(root: Path):
    if root.is_symlink():
        raise BackupError("Le coffre documentaire est un lien symbolique non autorisé.")
    if not root.exists():
        return []
    files = []
    for path in root.rglob("*"):
        if path.is_symlink():
            raise BackupError("Le coffre documentaire contient un lien symbolique non autorisé.")
        if path.is_file():
            files.append(path)
    return files


def create_backup(database_path: str | Path, storage_root: str | Path,
                  destination: str | Path, passphrase: str, *,
                  key_provider=None) -> dict:
    """Create an encrypted, integrity-checked backup without modifying source data."""
    database = _resolve_without_symlinks(database_path, "de la base")
    vault = _resolve_without_symlinks(storage_root, "du coffre documentaire")
    target = _resolve_without_symlinks(destination, "de destination")
    if not database.is_file() or database.is_symlink():
        raise BackupError("La base locale est introuvable ou non sûre.")
    if target == database or database in target.parents or target == vault or vault in target.parents:
        raise BackupError("Le fichier de sauvegarde ne peut pas remplacer les données sources.")
    target.parent.mkdir(parents=True, exist_ok=True)
    storage = SecureDocumentStorage(vault, key_provider=key_provider)
    try:
        data_key = storage._key()
    except Exception as exc:
        raise BackupError(f"Impossible de déverrouiller la clé documentaire : {exc}") from exc
    if len(data_key) != 32:
        raise BackupError("La clé documentaire locale est invalide.")

    with tempfile.TemporaryDirectory(prefix="pkangbayi-backup-") as temporary:
        work = Path(temporary)
        snapshot = work / "database.sqlite3"
        source_db = sqlite3.connect(str(database), timeout=30)
        target_db = sqlite3.connect(str(snapshot))
        try:
            source_db.backup(target_db)
            result = target_db.execute("PRAGMA integrity_check").fetchone()
            if not result or result[0] != "ok":
                raise BackupError("La vérification de la base locale a échoué.")
        finally:
            target_db.close()
            source_db.close()

        entries = {"database.sqlite3": snapshot}
        key_file = work / "document-key.raw"
        key_file.write_bytes(data_key)
        entries["document-key.raw"] = key_file
        for item in _safe_files(vault / "documents"):
            relative = PurePosixPath("documents") / item.relative_to(vault / "documents").as_posix()
            entries[relative.as_posix()] = item

        manifest = {
            "format": 1, "application": "PKANGBAYI",
            "files": {name: hashlib.sha256(path.read_bytes()).hexdigest()
                      for name, path in sorted(entries.items())},
        }
        manifest_file = work / "manifest.json"
        manifest_file.write_text(json.dumps(manifest, ensure_ascii=False, sort_keys=True), encoding="utf-8")
        archive_path = work / "payload.zip"
        with zipfile.ZipFile(archive_path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as archive:
            for name, path in entries.items():
                archive.write(path, name)
            archive.write(manifest_file, "manifest.json")
        payload = archive_path.read_bytes()
        if len(payload) > _MAX_BACKUP_BYTES:
            raise BackupError("La sauvegarde dépasse la taille maximale autorisée.")
        salt, nonce = os.urandom(_SALT_SIZE), os.urandom(_NONCE_SIZE)
        encrypted = _MAGIC + salt + nonce + AESGCM(_derive(passphrase, salt)).encrypt(nonce, payload, _MAGIC)
        temporary_target = target.with_name(target.name + "." + uuid4().hex + ".tmp")
        try:
            with temporary_target.open("xb") as stream:
                stream.write(encrypted)
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temporary_target, target)
        finally:
            temporary_target.unlink(missing_ok=True)
    return {"path": str(target), "size_bytes": target.stat().st_size,
            "sha256": hashlib.sha256(target.read_bytes()).hexdigest()}


def _decrypt_backup(path: Path, passphrase: str) -> bytes:
    if not path.is_file() or path.is_symlink() or path.stat().st_size > _MAX_BACKUP_BYTES:
        raise BackupError("Fichier de sauvegarde absent, non sûr ou trop volumineux.")
    raw = path.read_bytes()
    minimum = len(_MAGIC) + _SALT_SIZE + _NONCE_SIZE + 16
    if len(raw) < minimum or not raw.startswith(_MAGIC):
        raise BackupError("Format de sauvegarde PKANGBAYI invalide.")
    offset = len(_MAGIC)
    salt = raw[offset:offset + _SALT_SIZE]
    nonce = raw[offset + _SALT_SIZE:offset + _SALT_SIZE + _NONCE_SIZE]
    try:
        return AESGCM(_derive(passphrase, salt)).decrypt(
            nonce, raw[offset + _SALT_SIZE + _NONCE_SIZE:], _MAGIC
        )
    except Exception as exc:
        raise BackupError("Mot de passe incorrect ou sauvegarde endommagée.") from exc


def _extract_and_verify(payload: bytes, destination: Path) -> tuple[Path, bytes]:
    destination.mkdir(parents=True, exist_ok=True)
    archive_path = destination / "payload.zip"
    archive_path.write_bytes(payload)
    with zipfile.ZipFile(archive_path, "r") as archive:
        infos = archive.infolist()
        if len(infos) > _MAX_ARCHIVE_FILES:
            raise BackupError("La sauvegarde contient trop de fichiers.")
        if sum(info.file_size for info in infos) > _MAX_UNPACKED_BYTES:
            raise BackupError("La taille décompressée dépasse la limite autorisée.")
        names = set()
        for info in infos:
            item = PurePosixPath(info.filename)
            if item.is_absolute() or ".." in item.parts or not item.parts or "\\" in info.filename:
                raise BackupError("Chemin dangereux détecté dans la sauvegarde.")
            if info.filename in names:
                raise BackupError("Entrée dupliquée dans la sauvegarde.")
            names.add(info.filename)
        required = {"manifest.json", "database.sqlite3", "document-key.raw"}
        if not required.issubset(names):
            raise BackupError("La sauvegarde est incomplète.")
        manifest = json.loads(archive.read("manifest.json").decode("utf-8"))
        if manifest.get("application") != "PKANGBAYI" or manifest.get("format") != 1:
            raise BackupError("Version de sauvegarde non prise en charge.")
        expected = manifest.get("files")
        if not isinstance(expected, dict) or set(expected) != names - {"manifest.json"}:
            raise BackupError("Le manifeste ne correspond pas aux fichiers de la sauvegarde.")
        for name, digest in expected.items():
            content = archive.read(name)
            if hashlib.sha256(content).hexdigest() != digest:
                raise BackupError(f"Intégrité incorrecte pour {name}.")
            target = destination.joinpath(*PurePosixPath(name).parts)
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(content)
    key = (destination / "document-key.raw").read_bytes()
    if len(key) != 32:
        raise BackupError("Clé documentaire de sauvegarde invalide.")
    db_path = destination / "database.sqlite3"
    check = sqlite3.connect(str(db_path))
    try:
        integrity = check.execute("PRAGMA integrity_check").fetchone()
        tables = {row[0] for row in check.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        if not integrity or integrity[0] != "ok" or not {"persons", "user_accounts", "schema_migrations"}.issubset(tables):
            raise BackupError("La base contenue dans la sauvegarde est invalide ou incomplète.")
    finally:
        check.close()
    return db_path, key


def restore_backup(backup_path: str | Path, database_path: str | Path,
                   storage_root: str | Path, passphrase: str, *,
                   key_protector=None) -> dict:
    """Restore a verified backup, rewrapping the vault key for the current Windows user.

    Close PKANGBAYI before invoking this operation. Existing targets are moved aside
    and restored if any replacement step fails.
    """
    backup = _resolve_without_symlinks(backup_path, "de sauvegarde")
    database = _resolve_without_symlinks(database_path, "de destination de base")
    vault = _resolve_without_symlinks(storage_root, "de destination du coffre")
    if database.exists() and database.is_symlink():
        raise BackupError("La base de destination est un lien symbolique non autorisé.")
    if vault.exists() and vault.is_symlink():
        raise BackupError("Le coffre de destination est un lien symbolique non autorisé.")
    protector = key_protector or _dpapi_protect
    payload = _decrypt_backup(backup, passphrase)
    database.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="pkangbayi-restore-", dir=str(database.parent)) as temporary:
        work = Path(temporary)
        staged_db, data_key = _extract_and_verify(payload, work / "extracted")
        staged_vault = work / "vault"
        (staged_vault / "documents").mkdir(parents=True, exist_ok=True)
        source_docs = work / "extracted" / "documents"
        if source_docs.exists():
            for item in _safe_files(source_docs):
                relative = item.relative_to(source_docs)
                destination = staged_vault / "documents" / relative
                destination.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(item, destination)
        wrapped = protector(data_key)
        if not isinstance(wrapped, bytes) or not wrapped:
            raise BackupError("Impossible de protéger la clé documentaire pour ce compte Windows.")
        (staged_vault / "document-key.dpapi").write_bytes(wrapped)

        rollback = work / "previous"
        rollback.mkdir()
        old_db, old_vault = rollback / "database.sqlite3", rollback / "vault"
        moved_db = moved_vault = installed_db = installed_vault = False
        try:
            if database.exists():
                checkpoint = sqlite3.connect(str(database), timeout=15)
                try:
                    checkpoint_result = checkpoint.execute("PRAGMA wal_checkpoint(TRUNCATE)").fetchone()
                    if checkpoint_result and checkpoint_result[0] != 0:
                        raise BackupError("La base locale est encore utilisée. Fermez PKANGBAYI et réessayez.")
                finally:
                    checkpoint.close()
            for suffix in ("-wal", "-shm"):
                Path(str(database) + suffix).unlink(missing_ok=True)
            if database.exists():
                os.replace(database, old_db)
                moved_db = True
            if vault.exists():
                os.replace(vault, old_vault)
                moved_vault = True
            os.replace(staged_db, database)
            installed_db = True
            os.replace(staged_vault, vault)
            installed_vault = True
        except Exception as exc:
            if installed_vault and vault.exists():
                shutil.rmtree(vault, ignore_errors=True)
            if installed_db and database.exists():
                database.unlink(missing_ok=True)
            if moved_db and old_db.exists():
                os.replace(old_db, database)
            if moved_vault and old_vault.exists():
                os.replace(old_vault, vault)
            raise BackupError(f"Restauration annulée ; retour à l'état précédent tenté : {exc}") from exc
    return {"database_path": str(database), "storage_root": str(vault),
            "database_sha256": hashlib.sha256(database.read_bytes()).hexdigest()}
