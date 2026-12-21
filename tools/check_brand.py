#!/usr/bin/env python3
"""Verify ON동네 locked brand assets (SHA-256, PNG dimensions) and palette tokens.

Usage:
    python tools/check_brand.py           # Check assets & brand-mascot.md against brand-lock.json
    python tools/check_brand.py --update  # Refresh SHA-256 hashes after an intentional asset update
"""

from __future__ import annotations

import hashlib
import json
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LOCK_PATH = ROOT / "02_design" / "brand-lock.json"
DOC_PATH = ROOT / "02_design" / "brand-mascot.md"


def sha256_file(path: Path) -> str:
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


def update_lock() -> int:
    lock = json.loads(LOCK_PATH.read_text(encoding="utf-8"))
    for rel, spec in lock["assets"].items():
        path = ROOT / rel
        if not path.is_file():
            print(f"[ERROR] missing asset: {rel}", file=sys.stderr)
            return 1
        w, h, color_type = png_info(path)
        spec["sha256"] = sha256_file(path)
        spec["size"] = [w, h]
        spec["alpha"] = color_type in (4, 6)
    LOCK_PATH.write_text(json.dumps(lock, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Updated {LOCK_PATH.relative_to(ROOT)} ({len(lock['assets'])} assets)")
    return 0


def check_lock() -> int:
    if not LOCK_PATH.is_file():
        print(f"[ERROR] lock file missing: {LOCK_PATH}", file=sys.stderr)
        return 1

    lock = json.loads(LOCK_PATH.read_text(encoding="utf-8"))
    errors: list[str] = []

    for rel, spec in lock["assets"].items():
        path = ROOT / rel
        if not path.is_file():
            errors.append(f"missing asset: {rel}")
            continue
        actual_hash = sha256_file(path)
        if actual_hash != spec["sha256"]:
            errors.append(
                f"hash mismatch on {rel}\n"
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

    if not DOC_PATH.is_file():
        errors.append(f"missing doc: {DOC_PATH.relative_to(ROOT)}")
    else:
        doc_text = DOC_PATH.read_text(encoding="utf-8").upper()
        for name, hex_code in lock["colors"].items():
            if hex_code.upper() not in doc_text:
                errors.append(f"color token missing in brand-mascot.md: {name} ({hex_code})")

    if errors:
        print("[FAIL] Brand asset/color lint failed:", file=sys.stderr)
        for err in errors:
            print(f" - {err}", file=sys.stderr)
        print("의도한 변경이라면 `python tools/check_brand.py --update`로 해시를 갱신하세요.", file=sys.stderr)
        return 1

    print(
        f"[OK] Brand lint passed · assets {len(lock['assets'])}개 SHA-256 일치 · "
        f"colors {len(lock['colors'])}개 확인"
    )
    return 0


if __name__ == "__main__":
    if "--update" in sys.argv[1:]:
        raise SystemExit(update_lock())
    raise SystemExit(check_lock())
