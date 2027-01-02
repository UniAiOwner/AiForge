"""Runtime path confinement and secure local filesystem helpers (pure stdlib).

Enforces POSIX least-privilege permissions (0o700 dirs, 0o600 files), O_NOFOLLOW
symlink rejection, path-root confinement, and atomic temp/fsync/replace writes.
"""

from __future__ import annotations

import errno
import os
import stat
import tempfile
from contextlib import suppress
from pathlib import Path
from typing import TextIO

from aiforge.contracts import AiForgeError, ErrorCode


def _reject_nul(raw: str, label: str) -> None:
    if "\x00" in raw:
        raise AiForgeError(
            ErrorCode.POLICY_DENIED,
            f"Path confinement violation: NUL byte in {label}.",
            reason="PATH_CONFINEMENT_VIOLATION",
        )


def resolve_data_dir(explicit: str | Path | None = None) -> Path:
    """Resolve AiForge data directory without creating it or requiring PLUGIN_DATA.

    Precedence:
    1. explicit argument
    2. AIFORGE_DATA_DIR
    3. PLUGIN_DATA / "aiforge"
    4. XDG_DATA_HOME / "aiforge"
    5. ~/.local/share/aiforge
    """
    if explicit is not None:
        raw = str(explicit).strip()
        _reject_nul(raw, "explicit data_dir")
        if raw:
            return Path(raw).expanduser().resolve(strict=False)

    env_data = os.environ.get("AIFORGE_DATA_DIR", "").strip()
    if env_data:
        _reject_nul(env_data, "AIFORGE_DATA_DIR")
        return Path(env_data).expanduser().resolve(strict=False)

    env_plugin = os.environ.get("PLUGIN_DATA", "").strip()
    if env_plugin:
        _reject_nul(env_plugin, "PLUGIN_DATA")
        return (Path(env_plugin).expanduser() / "aiforge").resolve(strict=False)

    env_xdg = os.environ.get("XDG_DATA_HOME", "").strip()
    if env_xdg:
        _reject_nul(env_xdg, "XDG_DATA_HOME")
        return (Path(env_xdg).expanduser() / "aiforge").resolve(strict=False)

    return (Path.home() / ".local" / "share" / "aiforge").resolve(strict=False)


def confine_path(root: Path | str, candidate: str | Path) -> Path:
    """Resolve candidate strictly inside root; reject '..', NUL, absolute/symlink escapes."""
    raw_root = str(root)
    raw_cand = str(candidate)
    _reject_nul(raw_root, "root")
    _reject_nul(raw_cand, "path")
    if not raw_cand.strip():
        raise AiForgeError(
            ErrorCode.POLICY_DENIED,
            "Path confinement violation: empty path.",
            reason="PATH_CONFINEMENT_VIOLATION",
        )

    cand_path = Path(raw_cand)
    if ".." in cand_path.parts:
        raise AiForgeError(
            ErrorCode.POLICY_DENIED,
            "Path confinement violation: parent traversal '..' is forbidden.",
            reason="PATH_CONFINEMENT_VIOLATION",
        )

    resolved_root = Path(raw_root).expanduser().resolve(strict=False)
    combined = cand_path if cand_path.is_absolute() else (resolved_root / cand_path)
    resolved_cand = combined.resolve(strict=False)
    if not resolved_cand.is_relative_to(resolved_root):
        raise AiForgeError(
            ErrorCode.POLICY_DENIED,
            "Path confinement violation: resolved path escapes allowed root.",
            reason="PATH_CONFINEMENT_VIOLATION",
        )
    return resolved_cand


def ensure_secure_dir(path: Path | str, *, mode: int = 0o700) -> Path:
    """Create directory if missing and enforce 0o700 without following leaf symlinks."""
    raw = str(path)
    _reject_nul(raw, "directory")
    target = Path(raw)

    missing: list[Path] = []
    cur = target
    while not cur.exists() and not cur.is_symlink():
        if cur == cur.parent:
            break
        missing.append(cur)
        cur = cur.parent

    if target.is_symlink():
        raise AiForgeError(
            ErrorCode.POLICY_DENIED,
            "Refusing symlink directory.",
            reason="PATH_CONFINEMENT_VIOLATION",
        )

    for ancestor in reversed(missing):
        try:
            os.mkdir(ancestor, mode)
        except FileExistsError:
            pass
        if ancestor.is_symlink():
            raise AiForgeError(
                ErrorCode.POLICY_DENIED,
                "Refusing symlink directory.",
                reason="PATH_CONFINEMENT_VIOLATION",
            )
        fd_new = os.open(str(ancestor), os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        try:
            os.fchmod(fd_new, mode)
        finally:
            os.close(fd_new)

    try:
        fd = os.open(str(target), os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    except OSError as exc:
        if exc.errno in (errno.ELOOP, errno.ENOTDIR):
            raise AiForgeError(
                ErrorCode.POLICY_DENIED,
                "Refusing symlink or non-directory path.",
                reason="PATH_CONFINEMENT_VIOLATION",
            ) from exc
        raise
    try:
        st = os.fstat(fd)
        if not stat.S_ISDIR(st.st_mode):
            raise AiForgeError(
                ErrorCode.POLICY_DENIED,
                "Target path is not a directory.",
                reason="PATH_CONFINEMENT_VIOLATION",
            )
        if st.st_uid == os.geteuid() and (st.st_mode & 0o077):
            os.fchmod(fd, mode)
    finally:
        os.close(fd)
    return target


def dir_fsync(path: Path | str) -> None:
    """Flush directory entry metadata to disk without following symlinks."""
    raw = str(path)
    _reject_nul(raw, "directory")
    try:
        fd = os.open(raw, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    except OSError as exc:
        if exc.errno in (errno.ELOOP, errno.ENOTDIR):
            raise AiForgeError(
                ErrorCode.POLICY_DENIED,
                "Refusing symlink or non-directory path during dir_fsync.",
                reason="PATH_CONFINEMENT_VIOLATION",
            ) from exc
        raise
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def open_secure_append(path: Path | str, *, mode: int = 0o600, encoding: str = "utf-8") -> TextIO:
    """Open regular file for read+append with O_NOFOLLOW | O_CREAT | O_RDWR and 0o600."""
    raw = str(path)
    _reject_nul(raw, "file path")
    target = Path(raw)
    ensure_secure_dir(target.parent)

    flags = os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW
    try:
        fd = os.open(str(target), flags, mode)
    except OSError as exc:
        if exc.errno in (errno.ELOOP, errno.EISDIR):
            raise AiForgeError(
                ErrorCode.POLICY_DENIED,
                "Refusing symlink or directory path.",
                reason="PATH_CONFINEMENT_VIOLATION",
            ) from exc
        raise

    try:
        st = os.fstat(fd)
        if not stat.S_ISREG(st.st_mode):
            raise AiForgeError(
                ErrorCode.POLICY_DENIED,
                "Target path must be a regular file.",
                reason="PATH_CONFINEMENT_VIOLATION",
            )
        if st.st_uid == os.geteuid():
            os.fchmod(fd, mode)
        return os.fdopen(fd, "r+", encoding=encoding)
    except BaseException:
        os.close(fd)
        raise


def open_secure_read(path: Path | str, *, encoding: str = "utf-8") -> TextIO:
    """Open an existing regular file read-only with O_NOFOLLOW."""
    raw = str(path)
    _reject_nul(raw, "file path")
    try:
        fd = os.open(raw, os.O_RDONLY | os.O_NOFOLLOW)
    except OSError as exc:
        if exc.errno == errno.ELOOP:
            raise AiForgeError(
                ErrorCode.POLICY_DENIED,
                "Refusing symlink file path.",
                reason="PATH_CONFINEMENT_VIOLATION",
            ) from exc
        raise

    try:
        st = os.fstat(fd)
        if not stat.S_ISREG(st.st_mode):
            raise AiForgeError(
                ErrorCode.POLICY_DENIED,
                "Target path must be a regular file.",
                reason="PATH_CONFINEMENT_VIOLATION",
            )
        return os.fdopen(fd, "r", encoding=encoding)
    except BaseException:
        os.close(fd)
        raise


def atomic_write_text(path: Path | str, text: str, *, mode: int = 0o600) -> Path:
    """Atomically write UTF-8 text via temp file + fsync + os.replace + dir_fsync."""
    raw = str(path)
    _reject_nul(raw, "file path")
    target = Path(raw)
    if target.is_symlink():
        raise AiForgeError(
            ErrorCode.POLICY_DENIED,
            "Refusing to overwrite symlink path.",
            reason="PATH_CONFINEMENT_VIOLATION",
        )
    ensure_secure_dir(target.parent)

    fd, tmp_name = tempfile.mkstemp(
        prefix=f".{target.name}.",
        suffix=".tmp",
        dir=str(target.parent),
    )
    try:
        os.fchmod(fd, mode)
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(text)
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp_name, target)
        dir_fsync(target.parent)
    except BaseException:
        with suppress(OSError):
            os.unlink(tmp_name)
        raise
    return target
