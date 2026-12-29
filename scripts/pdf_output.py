"""Guardado atómico para los generadores de plantillas PDF."""
from pathlib import Path
import os
import tempfile


def save_atomic(doc, path):
    fd, temporary = tempfile.mkstemp(suffix='.pdf', dir=path.parent)
    os.close(fd)
    try:
        doc.save(temporary, garbage=4, deflate=True)
        os.replace(temporary, path)
    finally:
        Path(temporary).unlink(missing_ok=True)


