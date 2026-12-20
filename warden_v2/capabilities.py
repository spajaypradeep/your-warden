"""Ed25519 JWT capabilities using PyJWT and cryptography; no custom crypto."""

from __future__ import annotations

import sqlite3
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import jwt
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey


class CapabilityError(PermissionError):
    pass


def _now() -> datetime:
    return datetime.now(timezone.utc)


class CapabilityAuthority:
    """Gateway-side signing authority. Private key stays outside source control."""

    def __init__(self, private_key_path: str | Path):
        self.private_key_path = Path(private_key_path)
        self.private_key_path.parent.mkdir(parents=True, exist_ok=True)
        if not self.private_key_path.exists():
            key = Ed25519PrivateKey.generate()
            self.private_key_path.write_bytes(key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()))
            try:
                self.private_key_path.chmod(0o600)
            except OSError:
                pass
        self._private_pem = self.private_key_path.read_bytes()

    @property
    def public_key_pem(self) -> bytes:
        key = serialization.load_pem_private_key(self._private_pem, password=None)
        return key.public_key().public_bytes(serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo)

    def issue(self, *, subject: str, resource: str, operation: str, policy_version: str,
              audience: str, ttl_seconds: int = 60, single_use: bool = True) -> tuple[str, str]:
        if ttl_seconds <= 0:
            raise CapabilityError("Capability lifetime must be positive.")
        issued, jti = _now(), f"cap_{uuid.uuid4().hex}"
        claims = {"iss": "your-warden", "sub": subject, "res": resource, "op": operation,
                  "pv": policy_version, "aud": audience, "jti": jti, "iat": issued,
                  "exp": issued + timedelta(seconds=ttl_seconds), "single_use": single_use}
        return jwt.encode(claims, self._private_pem, algorithm="EdDSA"), jti


class CapabilityVerifier:
    """Resource-service-side verifier and SQLite revocation/replay store."""

    def __init__(self, public_key_pem: bytes, database_path: str | Path, audience: str):
        self.public_key_pem, self.database_path, self.audience = public_key_pem, str(database_path), audience
        conn = sqlite3.connect(self.database_path)
        try:
            conn.execute("CREATE TABLE IF NOT EXISTS capability_state (jti TEXT PRIMARY KEY, status TEXT NOT NULL, updated_at TEXT NOT NULL)")
            conn.commit()
        finally:
            conn.close()

    def revoke(self, jti: str) -> None:
        conn = sqlite3.connect(self.database_path)
        try:
            conn.execute("INSERT OR REPLACE INTO capability_state VALUES (?,?,?)", (jti, "REVOKED", _now().isoformat()))
            conn.commit()
        finally:
            conn.close()

    def verify_and_consume(self, token: str, policy_version: str) -> dict[str, Any]:
        try:
            claims = jwt.decode(token, self.public_key_pem, algorithms=["EdDSA"], audience=self.audience, issuer="your-warden", options={"require": ["exp", "sub", "res", "op", "pv", "jti"]})
        except jwt.PyJWTError as exc:
            raise CapabilityError("Capability signature, audience, issuer, or expiration is invalid.") from exc
        if claims.get("pv") != policy_version:
            raise CapabilityError("Capability was issued under a different policy version.")
        conn = sqlite3.connect(self.database_path, isolation_level=None)
        try:
            conn.execute("BEGIN IMMEDIATE")
            row = conn.execute("SELECT status FROM capability_state WHERE jti=?", (claims["jti"],)).fetchone()
            if row and row[0] in {"REVOKED", "CONSUMED"}:
                conn.execute("ROLLBACK")
                raise CapabilityError("Capability is revoked or already consumed.")
            if claims.get("single_use", True):
                conn.execute("INSERT INTO capability_state VALUES (?,?,?)", (claims["jti"], "CONSUMED", _now().isoformat()))
            conn.execute("COMMIT")
        finally:
            conn.close()
        return claims
