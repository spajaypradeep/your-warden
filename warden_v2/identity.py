"""Trusted local identity lookup. Roles are never accepted from tool requests."""

from __future__ import annotations

import hashlib
import json
import os
import secrets
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Mapping

from .models import Identity, TrustedSession


class IdentityError(PermissionError):
    pass


class IdentityRegistry:
    """Maps locally configured client keys to immutable trusted identities.

    In a production deployment this would be replaced by OS/user identity or a
    mutually authenticated local transport. Static development keys are only
    suitable for this synthetic local demonstrator.
    """

    def __init__(self, client_keys: Mapping[str, str], identities: Mapping[str, Identity]):
        self._client_keys = dict(client_keys)
        self._identities = dict(identities)

    def authenticate(self, presented_key: str | None, session_id: str) -> TrustedSession:
        if not presented_key or not session_id:
            raise IdentityError("Missing trusted client key or session identifier.")
        identity_id = self._client_keys.get(presented_key)
        if not identity_id:
            raise IdentityError("Unknown client key; request denied before policy evaluation.")
        identity = self._identities.get(identity_id)
        if not identity or not identity.can_request:
            raise IdentityError("Identity is not permitted to request protected tools.")
        return TrustedSession(session_id=session_id, identity=identity)

    def authenticate_approver(self, presented_key: str | None) -> Identity:
        if not presented_key:
            raise IdentityError("Missing approval authority key.")
        identity_id = self._client_keys.get(presented_key)
        identity = self._identities.get(identity_id) if identity_id else None
        if not identity or not identity.can_approve:
            raise IdentityError("Caller is not a trusted approval authority.")
        return identity


def random_development_key() -> str:
    """Useful for tests only; callers must provision and protect real keys."""
    return secrets.token_urlsafe(32)


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


class LocalCredentialStore:
    """Local demo credential registry that stores only SHA-256 token digests.

    The plaintext token is returned exactly once by ``provision``. This store
    provides expiry and revocation but is not a substitute for OS-backed user
    identity or inter-process authentication.
    """

    def __init__(self, path: str | Path, identities: Mapping[str, Identity]):
        self.path = Path(path)
        self.identities = dict(identities)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        if not self.path.exists():
            self._write({"credentials": []})

    def _read(self) -> dict:
        try:
            return json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise IdentityError("Local credential store is unavailable or invalid.") from exc

    def _write(self, data: dict) -> None:
        temporary = self.path.with_suffix(".tmp")
        temporary.write_text(json.dumps(data, sort_keys=True), encoding="utf-8")
        try:
            os.chmod(temporary, 0o600)
        except OSError:
            pass
        os.replace(temporary, self.path)
        try:
            os.chmod(self.path, 0o600)
        except OSError:
            pass

    @staticmethod
    def _digest(token: str) -> str:
        return hashlib.sha256(token.encode("utf-8")).hexdigest()

    def provision(self, identity_id: str, ttl_seconds: int = 900) -> tuple[str, str]:
        if identity_id not in self.identities or ttl_seconds <= 0:
            raise IdentityError("Cannot provision an unknown identity or non-positive lifetime.")
        token, credential_id = secrets.token_urlsafe(32), f"cred_{secrets.token_hex(12)}"
        data = self._read()
        data["credentials"].append({"credential_id": credential_id, "identity_id": identity_id,
            "token_digest": self._digest(token), "expires_at": (_utc_now() + timedelta(seconds=ttl_seconds)).isoformat(), "revoked": False})
        self._write(data)
        return credential_id, token

    def list_credentials(self) -> list[dict[str, object]]:
        """Return safe credential metadata; plaintext tokens and digests stay private."""
        now = _utc_now()
        output: list[dict[str, object]] = []
        for record in self._read().get("credentials", []):
            identity = self.identities.get(str(record.get("identity_id", "")))
            if identity is None:
                continue
            expires_at = str(record.get("expires_at", ""))
            expired = True
            try:
                expired = datetime.fromisoformat(expires_at) <= now
            except ValueError:
                pass
            output.append({"credential_id": str(record.get("credential_id", "")), "identity_id": identity.identity_id,
                           "role": identity.role, "expires_at": expires_at,
                           "revoked": bool(record.get("revoked", False)), "expired": expired})
        return output

    def credential_active(self, credential_id: str) -> bool:
        return any(str(item["credential_id"]) == credential_id and not bool(item["revoked"]) and not bool(item["expired"])
                   for item in self.list_credentials())

    def authenticate_with_credential(self, token: str | None) -> tuple[Identity, str]:
        """Authenticate and retain only the non-secret credential identifier."""
        if not token:
            raise IdentityError("Missing local credential.")
        token_digest = self._digest(token)
        for record in self._read()["credentials"]:
            if secrets.compare_digest(record["token_digest"], token_digest):
                if record["revoked"] or datetime.fromisoformat(record["expires_at"]) <= _utc_now():
                    raise IdentityError("Credential is revoked or expired.")
                identity = self.identities.get(record["identity_id"])
                if not identity:
                    raise IdentityError("Credential refers to an unknown identity.")
                return identity, str(record["credential_id"])
        raise IdentityError("Unknown local credential.")

    def revoke(self, credential_id: str) -> bool:
        data, changed = self._read(), False
        for record in data["credentials"]:
            if record["credential_id"] == credential_id and not record["revoked"]:
                record["revoked"] = True
                changed = True
        if changed:
            self._write(data)
        return changed

    def _identity_for(self, token: str | None) -> Identity:
        return self.authenticate_with_credential(token)[0]

    def authenticate(self, token: str | None, session_id: str) -> TrustedSession:
        identity = self._identity_for(token)
        if not session_id or not identity.can_request:
            raise IdentityError("Identity is not permitted to request protected tools.")
        return TrustedSession(session_id=session_id, identity=identity)

    def authenticate_approver(self, token: str | None) -> Identity:
        identity = self._identity_for(token)
        if not identity.can_approve:
            raise IdentityError("Credential is not a trusted approval authority.")
        return identity
