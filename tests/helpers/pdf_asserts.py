"""Helpers for asserting on fpdf2-generated PDF bytes."""

import re
import zlib


def pdf_contains(content: bytes, text: str) -> bool:
    """Return True if a rendered PDF contains the given text.

    fpdf2 compresses content streams with FlateDecode, so plain substring
    search on the PDF bytes would miss it; decompress every stream first.
    """
    decoded = bytearray()

    for match in re.finditer(rb"stream\r?\n(.*?)\r?\nendstream", content, re.DOTALL):
        stream = match.group(1)
        try:
            decoded.extend(zlib.decompress(stream))
        except zlib.error:
            continue

    return text.encode("latin-1") in bytes(decoded)


def pdf_text(content: bytes) -> str:
    """Return the decompressed text content of a PDF (for debugging)."""
    decoded = bytearray()
    for match in re.finditer(rb"stream\r?\n(.*?)\r?\nendstream", content, re.DOTALL):
        stream = match.group(1)
        try:
            decoded.extend(zlib.decompress(stream))
        except zlib.error:
            continue
    return bytes(decoded).decode("latin-1", errors="replace")
