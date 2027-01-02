"""Domain enums and hashing helper for evidence, claims, and assurance (pure stdlib).

Note: Untrusted excerpt fencing lives in aiforge.fencing (not here).
"""

from __future__ import annotations

import hashlib
from enum import Enum


class TrustTier(str, Enum):
    """Distinguishes Z3 formal proof (model-scoped) from test reruns and unverified sources."""

    UNVERIFIED = "unverified"
    HOST_REPORTED = "host_reported"
    TEST_EVIDENCE = "test_evidence"
    FORMAL_PROOF_SCOPED = "formal_proof_scoped"
    INDEPENDENTLY_VERIFIED = "independently_verified"


class ClaimConclusion(str, Enum):
    SUPPORTED = "supported"
    REFUTED = "refuted"
    MIXED = "mixed"
    INSUFFICIENT = "insufficient"
    UNVERIFIED = "unverified"


class LinkStance(str, Enum):
    SUPPORTS = "supports"
    REFUTES = "refutes"
    NEUTRAL = "neutral"


def sha256_text(text: str) -> str:
    """Return lowercase 64-hex SHA-256 of UTF-8 encoded text."""
    return hashlib.sha256(text.encode("utf-8")).hexdigest()
