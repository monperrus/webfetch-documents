"""The text of a PDF held in memory."""

from __future__ import annotations

import subprocess
import tempfile


def pdf_text(data: bytes) -> str:
    """Through a file: poppler's pdftotext does not read stdin in every version."""
    with tempfile.NamedTemporaryFile(suffix=".pdf") as f:
        f.write(data)
        f.flush()
        p = subprocess.run(["pdftotext", f.name, "-"], capture_output=True, text=True, check=False)
    if p.returncode != 0:
        raise RuntimeError(f"pdftotext exited {p.returncode}: {p.stderr[:200]}")
    return p.stdout
