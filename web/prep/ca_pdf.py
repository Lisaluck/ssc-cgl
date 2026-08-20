"""Minimal PDF writer (no extra packages). Helvetica, ASCII-safe text."""

from __future__ import annotations

from .current_affairs import CaMonth, core_months, one_liners


def _pdf_escape(text: str) -> str:
    return text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def _latin(text: str) -> str:
    repl = {
        "–": "-",
        "—": "-",
        "’": "'",
        "‘": "'",
        "“": '"',
        "”": '"',
        "₹": "Rs ",
        "•": "-",
        "\u00a0": " ",
    }
    for a, b in repl.items():
        text = text.replace(a, b)
    return "".join(ch if ord(ch) < 128 else "?" for ch in text)


def _wrap(text: str, width: int = 90) -> list[str]:
    words = text.split()
    lines: list[str] = []
    cur = ""
    for w in words:
        trial = (cur + " " + w).strip()
        if len(trial) <= width:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines or [""]


class _Doc:
    def __init__(self) -> None:
        self.pages: list[list[tuple[str, int, int, int]]] = []
        self._page: list[tuple[str, int, int, int]] = []
        self.y = 760

    def _new_page(self) -> None:
        if self._page:
            self.pages.append(self._page)
        self._page = []
        self.y = 760

    def add(self, text: str, size: int = 11) -> None:
        gap = 18 if size >= 13 else 14
        for part in _wrap(_latin(text), 86 if size >= 13 else 92):
            if self.y < 56:
                self._new_page()
            self._page.append((part, 48, self.y, size))
            self.y -= gap

    def space(self, h: int = 8) -> None:
        self.y -= h
        if self.y < 56:
            self._new_page()

    def finish(self) -> bytes:
        if self._page:
            self.pages.append(self._page)
        return _assemble(self.pages)


def build_month_pdf(month: CaMonth) -> bytes:
    doc = _Doc()
    doc.add(f"SSC CGL Current Affairs — {month.label}", 16)
    doc.add("Built by Leelima | Original exam notes | Not a coaching-institute PDF", 9)
    doc.add(f"{month.period} | Read in {month.minutes}", 11)
    doc.add(month.intro, 11)
    doc.space(6)
    n = 0
    for heading, facts in month.sections:
        doc.add(heading, 13)
        for fact in facts:
            n += 1
            doc.add(f"{n}. {fact}", 11)
        doc.space(4)
    return doc.finish()


def build_combined_pdf() -> bytes:
    doc = _Doc()
    doc.add("SSC CGL Current Affairs — last 6 months (Feb to Jul 2026)", 15)
    doc.add("Built by Leelima | Original exam notes | 20 minutes per month", 9)
    doc.space(6)
    n = 0
    for month in core_months():
        doc.add(month.label.upper(), 13)
        for fact in one_liners(month):
            n += 1
            doc.add(f"{n}. {fact}", 11)
        doc.space(8)
    return doc.finish()


def _assemble(pages: list[list[tuple[str, int, int, int]]]) -> bytes:
    if not pages:
        pages = [[("SSC CGL Current Affairs", 48, 760, 14)]]
    streams = []
    for lines in pages:
        chunks = ["BT"]
        last_size = None
        for text, x, y, size in lines:
            if size != last_size:
                chunks.append(f"/F1 {size} Tf")
                last_size = size
            chunks.append(f"1 0 0 1 {x} {y} Tm ({_pdf_escape(text)}) Tj")
        chunks.append("ET")
        streams.append("\n".join(chunks).encode("latin-1", "replace"))

    n = len(streams)
    font_id = 1
    content_ids = list(range(2, 2 + n))
    page_ids = list(range(2 + n, 2 + 2 * n))
    pages_id = 2 + 2 * n
    catalog_id = pages_id + 1

    objs: list[bytes] = [b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"]
    for stream in streams:
        objs.append(
            f"<< /Length {len(stream)} >>\nstream\n".encode("ascii") + stream + b"\nendstream"
        )
    for cid in content_ids:
        objs.append(
            (
                f"<< /Type /Page /Parent {pages_id} 0 R /MediaBox [0 0 612 792] "
                f"/Resources << /Font << /F1 {font_id} 0 R >> >> /Contents {cid} 0 R >>"
            ).encode("ascii")
        )
    kids = " ".join(f"{pid} 0 R" for pid in page_ids)
    objs.append(f"<< /Type /Pages /Kids [{kids}] /Count {n} >>".encode("ascii"))
    objs.append(f"<< /Type /Catalog /Pages {pages_id} 0 R >>".encode("ascii"))

    out = bytearray(b"%PDF-1.4\n")
    offsets = [0]
    for i, body in enumerate(objs, start=1):
        offsets.append(len(out))
        out.extend(f"{i} 0 obj\n".encode("ascii"))
        out.extend(body)
        out.extend(b"\nendobj\n")
    xref_at = len(out)
    out.extend(f"xref\n0 {len(objs) + 1}\n".encode("ascii"))
    out.extend(b"0000000000 65535 f \n")
    for off in offsets[1:]:
        out.extend(f"{off:010d} 00000 n \n".encode("ascii"))
    out.extend(
        f"trailer\n<< /Size {len(objs) + 1} /Root {catalog_id} 0 R >>\nstartxref\n{xref_at}\n%%EOF\n".encode(
            "ascii"
        )
    )
    return bytes(out)
