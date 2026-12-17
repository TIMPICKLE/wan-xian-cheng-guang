"""Binary output pipeline.

On this Windows host files written directly by Python may be transparently
EFS-encrypted and then unreadable by other tools (read_image / GDI / other
agents).  The ``stdout`` mode therefore never opens output files: it frames
each artifact as base64 on stdout and the PowerShell wrapper
(``tools/render.ps1``) writes the bytes with ``[IO.File]::WriteAllBytes``.
"""
from __future__ import annotations

import base64
import hashlib
import os
import sys
from pathlib import Path
from typing import List

HEADER = "@@MANGAFILE@@"
FOOTER = "@@MANGAEND@@"
DONE = "@@MANGADONE@@"
LINE = 76


class Emitter:
    def __init__(self, out_dir, mode: str = "direct"):
        self.out_dir = Path(out_dir)
        self.mode = mode
        self.manifest: List[dict] = []

    def add(self, rel_path: str, data: bytes) -> dict:
        rel = rel_path.replace("\\", "/")
        digest = hashlib.sha256(data).hexdigest()
        entry = {"path": rel, "bytes": len(data), "sha256": digest}
        self.manifest.append(entry)
        if self.mode == "stdout":
            name_b64 = base64.b64encode(rel.encode("utf-8")).decode("ascii")
            out = sys.stdout
            out.write(f"{HEADER} {name_b64} {len(data)} {digest}\n")
            b64 = base64.b64encode(data).decode("ascii")
            for i in range(0, len(b64), LINE):
                out.write(b64[i:i + LINE])
                out.write("\n")
            out.write(f"{FOOTER}\n")
            out.flush()
        else:
            p = self.out_dir / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            with open(p, "wb") as fh:
                fh.write(data)
            print(f"[write] {p} ({len(data)} bytes)", file=sys.stderr)
        return entry

    def finish(self) -> None:
        if self.mode == "stdout":
            sys.stdout.write(f"{DONE} {len(self.manifest)}\n")
            sys.stdout.flush()
