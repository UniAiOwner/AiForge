"""Phase 2 Evidence, Claims, Contradictions, and Assurance domain contracts (Doc 11 + C2)."""

from __future__ import annotations

import hashlib
from enum import Enum


class TrustTier(str, Enum):
    """Distinguishes Z3 formal proof (model-scoped) from test reruns (Correction C2)."""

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
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def wrap_untrusted_excerpt(source_locator: str, content_excerpt: str) -> str:
    """Fence external research excerpts as data, never executable instructions."""
    safe_loc = source_locator.replace('"', "'")
    return f'<untrusted-source locator="{safe_loc}">\n{content_excerpt}\n</untrusted-source>'
