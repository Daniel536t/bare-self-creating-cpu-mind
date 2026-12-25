#!/usr/bin/env python3
"""Restore binary files stored as base64 text (GitHub connector pushes text only)."""
import base64
from pathlib import Path
for b64 in Path(__file__).parent.glob("*.b64"):
    out = b64.with_suffix("")
    out.write_bytes(base64.b64decode(b64.read_text()))
    print("restored", out.name)
