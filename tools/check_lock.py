#!/usr/bin/env python3
"""Verify ON동네 consensus-locked artifact files, versions, brand assets, and colors.

Text documents are hashed after normalizing CRLF -> LF so hashes stay identical
across Windows, macOS, and Linux checkouts. Binary PNG assets are hashed raw.

Usage:
    python tools/check_lock.py           # Check all locked versions, documents, assets, colors
    python tools/check_lock.py --update  # Refresh hashes/versions after an agreed change
"""

from __future__ import annotations

import hashlib
import json
import re
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LOCK_PATH = ROOT / "artifact-lock.json"
CONSTITUTION_PATH = ROOT / ".specify" / "memory" / "constitution.md"
INTEGRATION_PATH = ROOT / ".specify" / "integration.json"
BRAND_DOC_PATH = ROOT / "02_design" / "brand-mascot.md"


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_text_lf(path: Path) -> str:
    raw = path.read_bytes().replace(b"\r\n", b"\n")
    return sha256_bytes(raw)


def sha256_binary(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def png_info(path: Path) -> tuple[int, int, int]:
    """Return (width, height, color_type) from a PNG IHDR header."""
    with path.open("rb") as f:
        header = f.read(26)
    if len(header) < 26 or header[:8] != b"\x89PNG\r\n\x1a\n" or header[12:16] != b"IHDR":
        raise ValueError(f"Not a valid PNG: {path}")
    width, height = struct.unpack(">II", header[16:24])
    color_type = header[25]
    return width, height, color_type


def read_constitution_version() -> str | None:
    if not CONSTITUTION_PATH.is_file():
        return None
    text = CONSTITUTION_PATH.read_text(encoding="utf-8")
    m = re.search(r"\*\*Version\*\*:\s*([0-9]+\.[0-9]+\.[0-9]+(?:-[A-Za-z0-9.]+)?)", text)
    return m.group(1) if m else None


def read_speckit_version() -> str | None:
    if not INTEGRATION_PATH.is_file():
        return None
    data = json.loads(INTEGRATION_PATH.read_text(encoding="utf-8"))
    return data.get("version")


def update_lock() -> int:
    lock = json.loads(LOCK_PATH.read_text(encoding="utf-8"))

    c_ver = read_constitution_version()
    if c_ver:
        lock["versions"]["constitution"] = c_ver
    s_ver = read_speckit_version()
    if s_ver:
        lock["versions"]["speckit"] = s_ver

    for rel, spec in lock["documents"].items():
        path = ROOT / rel
        if not path.is_file():
            print(f"[ERROR] missing locked document: {rel}", file=sys.stderr)
            return 1
        spec["sha256"] = sha256_text_lf(path)

    for rel, spec in lock["assets"].items():
        path = ROOT / rel
        if not path.is_file():
            print(f"[ERROR] missing locked asset: {rel}", file=sys.stderr)
            return 1
        w, h, color_type = png_info(path)
        spec["sha256"] = sha256_binary(path)
        spec["size"] = [w, h]
        spec["alpha"] = color_type in (4, 6)

    LOCK_PATH.write_text(json.dumps(lock, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(
        f"Updated artifact-lock.json · "
        f"documents {len(lock['documents'])}개 · assets {len(lock['assets'])}개 · "
        f"constitution {lock['versions']['constitution']} · speckit {lock['versions']['speckit']}"
    )
    return 0


def check_lock() -> int:
    if not LOCK_PATH.is_file():
        print(f"[ERROR] lock file missing: {LOCK_PATH}", file=sys.stderr)
        return 1

    lock = json.loads(LOCK_PATH.read_text(encoding="utf-8"))
    errors: list[str] = []

    # 1. Version checks
    expected_const = lock["versions"]["constitution"]
    actual_const = read_constitution_version()
    if actual_const != expected_const:
        errors.append(f"constitution version mismatch: expected {expected_const}, got {actual_const}")

    expected_sk = lock["versions"]["speckit"]
    actual_sk = read_speckit_version()
    if actual_sk != expected_sk:
        errors.append(f"speckit version mismatch: expected {expected_sk}, got {actual_sk}")

    # 2. Locked documents (LF-normalized SHA-256)
    for rel, spec in lock["documents"].items():
        path = ROOT / rel
        reason = spec.get("reason", "")
        if not path.is_file():
            errors.append(f"missing locked document: {rel} ({reason})")
            continue
        actual_hash = sha256_text_lf(path)
        if actual_hash != spec["sha256"]:
            errors.append(
                f"locked document changed: {rel}\n"
                f"  사유:     {reason}\n"
                f"  expected: {spec['sha256']}\n"
                f"  actual:   {actual_hash}"
            )

    # 3. Locked binary assets (raw SHA-256 + PNG IHDR)
    for rel, spec in lock["assets"].items():
        path = ROOT / rel
        reason = spec.get("reason", "")
        if not path.is_file():
            errors.append(f"missing locked asset: {rel} ({reason})")
            continue
        actual_hash = sha256_binary(path)
        if actual_hash != spec["sha256"]:
            errors.append(
                f"locked asset changed: {rel}\n"
                f"  사유:     {reason}\n"
                f"  expected: {spec['sha256']}\n"
                f"  actual:   {actual_hash}"
            )
        try:
            w, h, color_type = png_info(path)
        except ValueError as e:
            errors.append(str(e))
            continue
        if [w, h] != spec["size"]:
            errors.append(f"size mismatch on {rel}: expected {spec['size']}, got {[w, h]}")
        if spec.get("alpha") and color_type not in (4, 6):
            errors.append(f"alpha channel missing on {rel} (PNG color_type={color_type})")

    # 4. Brand colors in brand-mascot.md
    if not BRAND_DOC_PATH.is_file():
        errors.append(f"missing doc: {BRAND_DOC_PATH.relative_to(ROOT)}")
    else:
        doc_text = BRAND_DOC_PATH.read_text(encoding="utf-8").upper()
        for name, hex_code in lock["colors"].items():
            if hex_code.upper() not in doc_text:
                errors.append(f"color token missing in brand-mascot.md: {name} ({hex_code})")

    # 5. Keep .agents and .claude copies of team skills in sync
    for skill_name in ("ondongne-lock", "handoff"):
        s_agents = ROOT / ".agents" / "skills" / skill_name / "SKILL.md"
        s_claude = ROOT / ".claude" / "skills" / skill_name / "SKILL.md"
        if not s_agents.is_file() or not s_claude.is_file():
            errors.append(f"{skill_name} skill missing in .agents/skills or .claude/skills")
        elif sha256_text_lf(s_agents) != sha256_text_lf(s_claude):
            errors.append(f"{skill_name} SKILL.md mismatch between .agents/skills and .claude/skills")

    if errors:
        print("[FAIL] Artifact lock verification failed:", file=sys.stderr)
        for err in errors:
            print(f" - {err}", file=sys.stderr)
        print(
            "\n합의된 변경이라면 `python tools/check_lock.py --update`로 artifact-lock.json을 갱신하고 MR에 변경 사유를 남기세요.",
            file=sys.stderr,
        )
        return 1

    print(
        f"[OK] Artifact lock passed · "
        f"constitution {expected_const} · speckit {expected_sk} · "
        f"docs {len(lock['documents'])}개 · assets {len(lock['assets'])}개 · "
        f"colors {len(lock['colors'])}개"
    )
    return 0


if __name__ == "__main__":
    if "--update" in sys.argv[1:]:
        raise SystemExit(update_lock())
    raise SystemExit(check_lock())
