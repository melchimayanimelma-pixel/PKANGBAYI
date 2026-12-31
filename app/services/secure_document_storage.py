"""Encrypted private storage for personal and judicial documents.

Document content is encrypted with AES-256-GCM. The random data key is protected
with Windows DPAPI for the current Windows user; callers may inject a key provider
for automated tests. Plaintext is never written to disk.
"""
from __future__ import annotations

import ctypes
import hashlib
import os
import re
import sqlite3
import tempfile
from datetime import datetime, timezone
from ctypes import wintypes
from pathlib import Path, PurePosixPath
from uuid import uuid4

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from app.services.security import require_permissions, require_document_category_permission
from app.services.title_workflow import register_document, _audit

_MAGIC = b"PKDOC1"
_NONCE_SIZE = 12
_MAX_DOCUMENT_BYTES = 100 * 1024 * 1024


class DocumentStorageError(ValueError):
    """Document could not be safely stored or opened."""


class _DATA_BLOB(ctypes.Structure):
    _fields_ = [("cbData", wintypes.DWORD), ("pbData", ctypes.POINTER(ctypes.c_byte))]


def _blob(data: bytes):
    buffer = ctypes.create_string_buffer(data)
    return _DATA_BLOB(len(data), ctypes.cast(buffer, ctypes.POINTER(ctypes.c_byte))), buffer


def _dpapi_protect(data: bytes) -> bytes:
    if os.name != "nt":
        raise DocumentStorageError("La protection de la clé nécessite Windows.")
    crypt32, kernel32 = ctypes.windll.crypt32, ctypes.windll.kernel32
    crypt32.CryptProtectData.argtypes = [ctypes.POINTER(_DATA_BLOB), wintypes.LPCWSTR, ctypes.POINTER(_DATA_BLOB), ctypes.c_void_p, ctypes.c_void_p, wintypes.DWORD, ctypes.POINTER(_DATA_BLOB)]
    crypt32.CryptProtectData.restype = wintypes.BOOL
    kernel32.LocalFree.argtypes = [ctypes.c_void_p]
    kernel32.LocalFree.restype = ctypes.c_void_p
    source, keepalive = _blob(data)
    output = _DATA_BLOB()
    if not crypt32.CryptProtectData(ctypes.byref(source), "PKANGBAYI document key",
                                    None, None, None, 0x1, ctypes.byref(output)):
        raise DocumentStorageError("Windows n'a pas pu protéger la clé de chiffrement.")
    try:
        return ctypes.string_at(output.pbData, output.cbData)
    finally:
        kernel32.LocalFree(output.pbData)


def _dpapi_unprotect(data: bytes) -> bytes:
    if os.name != "nt":
        raise DocumentStorageError("La protection de la clé nécessite Windows.")
    crypt32, kernel32 = ctypes.windll.crypt32, ctypes.windll.kernel32
    crypt32.CryptUnprotectData.argtypes = [ctypes.POINTER(_DATA_BLOB), ctypes.POINTER(wintypes.LPWSTR), ctypes.POINTER(_DATA_BLOB), ctypes.c_void_p, ctypes.c_void_p, wintypes.DWORD, ctypes.POINTER(_DATA_BLOB)]
    crypt32.CryptUnprotectData.restype = wintypes.BOOL
    kernel32.LocalFree.argtypes = [ctypes.c_void_p]
    kernel32.LocalFree.restype = ctypes.c_void_p
    source, keepalive = _blob(data)
    output = _DATA_BLOB()
    if not crypt32.CryptUnprotectData(ctypes.byref(source), None, None, None, None,
                                      0x1, ctypes.byref(output)):
        raise DocumentStorageError("Windows n'a pas pu déverrouiller la clé de chiffrement.")
    try:
        return ctypes.string_at(output.pbData, output.cbData)
    finally:
        kernel32.LocalFree(output.pbData)


class SecureDocumentStorage:
    def __init__(self, root: str | Path, *, key_provider=None):
        self.root = Path(root).resolve()
        self.documents_dir = self.root / "documents"
        self.key_provider = key_provider

    def _key(self) -> bytes:
        if self.key_provider is not None:
            key = self.key_provider()
            if not isinstance(key, bytes) or len(key) != 32:
                raise DocumentStorageError("Le fournisseur de clé doit retourner 32 octets.")
            return key
        self.root.mkdir(parents=True, exist_ok=True)
        key_path = self.root / "document-key.dpapi"
        if key_path.exists():
            if key_path.is_symlink() or not key_path.is_file():
                raise DocumentStorageError("Fichier de clé non sûr.")
            key = _dpapi_unprotect(key_path.read_bytes())
        else:
            key = AESGCM.generate_key(bit_length=256)
            protected = _dpapi_protect(key)
            fd, temporary = tempfile.mkstemp(prefix="key-", dir=str(self.root))
            try:
                with os.fdopen(fd, "wb") as stream:
                    stream.write(protected)
                    stream.flush()
                    os.fsync(stream.fileno())
                os.replace(temporary, key_path)
            finally:
                if os.path.exists(temporary):
                    os.unlink(temporary)
        if len(key) != 32:
            raise DocumentStorageError("Clé de chiffrement invalide.")
        return key

    def store(self, connection: sqlite3.Connection, *, actor_id: str,
              person_id: str, category: str, original_filename: str,
              content: bytes, mime_type: str | None, received_at: str,
              document_date: str | None, reason: str, now: str, medical_confidential: bool = False) -> str:
        require_document_category_permission(connection, actor_id, category, "register", medical_confidential)
        if not isinstance(content, bytes) or not content:
            raise DocumentStorageError("Le fichier est vide ou illisible.")
        if len(content) > _MAX_DOCUMENT_BYTES:
            raise DocumentStorageError("La taille maximale autorisée est de 100 Mo.")
        if not original_filename or Path(original_filename).name != original_filename or "/" in original_filename or "\\" in original_filename or any(
            ord(char) < 32 for char in original_filename
        ):
            raise DocumentStorageError("Nom de fichier original invalide.")
        if not category.strip() or not reason.strip():
            raise DocumentStorageError("La catégorie et le motif sont obligatoires.")
        if connection.execute("SELECT 1 FROM persons WHERE id=?", (person_id,)).fetchone() is None:
            raise DocumentStorageError("Dossier individuel introuvable.")
        token = str(uuid4())
        relative = PurePosixPath("documents") / (token + ".pkdoc")
        nonce = os.urandom(_NONCE_SIZE)
        encrypted = _MAGIC + nonce + AESGCM(self._key()).encrypt(nonce, content, token.encode("ascii"))
        self.documents_dir.mkdir(parents=True, exist_ok=True)
        target = self.documents_dir / (token + ".pkdoc")
        if target.exists() or target.is_symlink():
            raise DocumentStorageError("Collision de stockage. Réessayez.")
        fd, temporary = tempfile.mkstemp(prefix="upload-", dir=str(self.documents_dir))
        try:
            with os.fdopen(fd, "wb") as stream:
                stream.write(encrypted)
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temporary, target)
            try:
                return register_document(
                    connection, actor_id=actor_id, owner_entity_type="person",
                    owner_entity_id=person_id, document_category=category.strip(),
                    original_filename=original_filename, stored_relative_path=relative.as_posix(),
                    mime_type=mime_type, size_bytes=len(content),
                    sha256=hashlib.sha256(content).hexdigest(), received_at=received_at,
                    document_date=document_date, reason=reason, now=now,
                    medical_confidential=medical_confidential
                )
            except Exception:
                target.unlink(missing_ok=True)
                raise
        finally:
            if os.path.exists(temporary):
                os.unlink(temporary)

    def open(self, connection: sqlite3.Connection, *, actor_id: str,
             document_id: str) -> tuple[str, str, bytes]:
        row = connection.execute(
            """SELECT original_filename, stored_relative_path, size_bytes, sha256, mime_type, document_category, medical_confidential
               FROM documents WHERE id=?""", (document_id,)
        ).fetchone()
        if row is None:
            raise DocumentStorageError("Document introuvable.")
        require_document_category_permission(connection, actor_id, row["document_category"], "view", bool(row["medical_confidential"]))
        relative = PurePosixPath(row["stored_relative_path"])
        if relative.is_absolute() or ".." in relative.parts or len(relative.parts) != 2 or relative.parts[0] != "documents":
            raise DocumentStorageError("Chemin de document invalide.")
        filename = relative.name
        match = re.fullmatch(r"([0-9a-f-]{36})\.pkdoc", filename)
        if not match:
            raise DocumentStorageError("Nom de stockage invalide.")
        token = match.group(1)
        target = self.documents_dir / filename
        try:
            if target.is_symlink() or not target.is_file():
                raise DocumentStorageError("Le fichier documentaire est absent ou non sûr.")
            resolved = target.resolve(strict=True)
            if self.documents_dir.resolve() not in resolved.parents:
                raise DocumentStorageError("Le fichier sort du répertoire privé.")
            raw = target.read_bytes()
            if len(raw) < len(_MAGIC) + _NONCE_SIZE + 16 or not raw.startswith(_MAGIC):
                raise DocumentStorageError("Format de document chiffré invalide.")
            nonce = raw[len(_MAGIC):len(_MAGIC) + _NONCE_SIZE]
            plaintext = AESGCM(self._key()).decrypt(
                nonce, raw[len(_MAGIC) + _NONCE_SIZE:], token.encode("ascii")
            )
        except DocumentStorageError:
            raise
        except Exception as exc:
            raise DocumentStorageError("Impossible de déchiffrer le document : clé incorrecte ou fichier altéré.") from exc
        if len(plaintext) != row["size_bytes"] or hashlib.sha256(plaintext).hexdigest() != row["sha256"]:
            raise DocumentStorageError("L'intégrité du document n'est pas valide.")
        _audit(connection, actor_id, "document.open", "document", document_id, "Consultation ou export de la pièce depuis le dossier individuel", row["sha256"], datetime.now(timezone.utc).isoformat())
        return row["original_filename"], row["mime_type"] or "application/octet-stream", plaintext
