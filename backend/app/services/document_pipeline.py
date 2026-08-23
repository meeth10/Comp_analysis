from __future__ import annotations
from dataclasses import dataclass, field
from pathlib import Path
import re

@dataclass
class TextBlock:
    page_number: int
    text: str
    block_type: str = "text"

@dataclass
class ExtractedTable:
    """A page's table as pdfplumber (or an equivalent extractor) sees it: a
    grid of raw cell strings. Row/column interpretation (which row is the
    period header, which column is the metric label) happens downstream in
    table_extraction.py, which is deterministic and knows financial-statement
    conventions -- this class just preserves the raw structure and its page.
    """
    page_number: int
    rows: list[list[str | None]]
    caption: str = ""       # nearest "Standalone"/"Consolidated" heading word above the table
    context_text: str = ""  # broader text positioned above the table on the page, used to recover a
                             # period-type caption ("Three months ended"/"Year ended") that a real
                             # document states once, as its own line, rather than repeating per cell

@dataclass
class ParsedDocument:
    file_name: str
    pages: list[TextBlock]
    raw_text: str
    parser: str
    warnings: list[str] = field(default_factory=list)
    tables: list[ExtractedTable] = field(default_factory=list)
    is_scanned: bool = False

@dataclass
class CandidateFact:
    label: str
    value: float
    page_number: int
    source_text: str
    confidence: float
    adjustment_notes: str | None = None
    normalization_notes: str | None = None
    period: dict | None = None   # overrides the document-level period when a table column names its own period (e.g. FY24 vs FY25 side by side)
    basis: str | None = None     # overrides the document-level reporting basis when a nearby heading names it (e.g. a standalone table inside a consolidated-default document)

def _scanned_heuristic(pages: list[TextBlock]) -> bool:
    if not pages:
        return True
    avg_chars = sum(len(p.text.strip()) for p in pages) / len(pages)
    return avg_chars < 40

_HEADING_NEAR_TABLE = re.compile(r"(standalone|consolidated)", re.I)

class PDFParser:
    """Page-aware, table-aware PDF parser.

    Dispatch is explicit and based on the file's own signature, never on a
    caught exception: real PDFs (%PDF- magic bytes) go through pdfplumber
    (text + tables in one pass), falling back to pypdf for text-only
    extraction if pdfplumber can't be imported or fails, and to a minimal
    parenthesis-string parser as a last resort for malformed-but-%PDF-prefixed
    files. Anything that isn't a real PDF is treated as a deterministic text
    fixture (used by the test suite): \\f splits pages, and no PDF library is
    ever invoked on it, so no PDF-library warnings are printed for normal
    text input.
    """
    def parse(self, path: str) -> ParsedDocument:
        file_name = Path(path).name
        data = Path(path).read_bytes()
        is_real_pdf = data[:5] == b"%PDF-"
        if is_real_pdf:
            plumber_doc = self._try_pdfplumber(path, file_name)
            if plumber_doc:
                # pdfplumber successfully opened the file -- trust its verdict
                # even when it found nothing, rather than falling through to
                # weaker extractors. In particular, _fallback_pdf's naive
                # parenthesis-string scraping can pull seemingly-plausible
                # "text" out of a genuinely image-only PDF's internal binary
                # streams (font subsets, XObject metadata, ...), which would
                # otherwise defeat the scanned-document detection below.
                return plumber_doc
            pypdf_doc = self._try_pypdf(path, file_name)
            if pypdf_doc:
                return pypdf_doc
            return self._fallback_pdf(data, file_name)
        parts = data.decode("utf-8", errors="ignore").split("\f")
        pages = [TextBlock(i + 1, part) for i, part in enumerate(parts)]
        return ParsedDocument(file_name, pages, "\f".join(p.text for p in pages), "text_fixture")

    def _try_pdfplumber(self, path: str, file_name: str) -> ParsedDocument | None:
        try:
            import pdfplumber
        except Exception:
            return None
        try:
            pages: list[TextBlock] = []
            tables: list[ExtractedTable] = []
            has_images = False
            with pdfplumber.open(path) as pdf:
                for i, page in enumerate(pdf.pages):
                    page_number = i + 1
                    text = page.extract_text() or ""
                    pages.append(TextBlock(page_number, text))
                    if not text.strip():
                        try:
                            if page.images:
                                has_images = True
                        except Exception:
                            pass
                    try:
                        words = page.extract_words()
                        found_tables = page.find_tables()
                    except Exception:
                        words, found_tables = [], []
                    for pt in found_tables:
                        try:
                            raw_rows = pt.extract()
                        except Exception:
                            continue
                        if not raw_rows or len(raw_rows) < 2:
                            continue
                        rows = [[(cell or "").strip() for cell in row] for row in raw_rows]
                        table_top = pt.bbox[1]
                        # Caption = the nearest "Standalone"/"Consolidated" heading word positioned
                        # ABOVE this specific table (by y-coordinate), not just anywhere on the page --
                        # a page can legitimately contain both a standalone AND a consolidated table.
                        above = [w for w in words if w.get("bottom", 1e9) <= table_top and _HEADING_NEAR_TABLE.search(w.get("text", ""))]
                        caption = max(above, key=lambda w: w["bottom"])["text"] if above else ""
                        # Context: the last ~200 chars of text positioned above the table, in reading
                        # order -- covers a period-type caption ("Three months ended June 30, 2026")
                        # stated as its own line rather than repeated in every column header cell.
                        above_words = sorted(
                            (w for w in words if w.get("bottom", 1e9) <= table_top),
                            key=lambda w: (round(w.get("top", 0)), w.get("x0", 0)),
                        )
                        context_text = " ".join(w["text"] for w in above_words)[-200:]
                        tables.append(ExtractedTable(page_number, rows, caption, context_text))
            full_text = "\n".join(p.text for p in pages)
            has_real_text = bool(full_text.strip()) or bool(tables)
            if not has_real_text and not has_images and not pages:
                return None  # pdfplumber couldn't even see any pages; let pypdf/fallback try
            is_scanned = (not has_real_text) and (has_images or _scanned_heuristic(pages))
            warnings = ["This document appears image-based. OCR extraction will be used and may require review."] if is_scanned else []
            return ParsedDocument(file_name, pages, full_text, "pdfplumber", warnings, tables, is_scanned)
        except Exception:
            return None

    def _try_pypdf(self, path: str, file_name: str) -> ParsedDocument | None:
        try:
            from pypdf import PdfReader
            reader = PdfReader(path)
            pages = [TextBlock(i + 1, page.extract_text() or "") for i, page in enumerate(reader.pages)]
            text = "\n".join(p.text for p in pages)
            if not text.strip():
                return None
            is_scanned = _scanned_heuristic(pages)
            warnings = ["This document appears image-based. OCR extraction will be used and may require review."] if is_scanned else []
            return ParsedDocument(file_name, pages, text, "pypdf", warnings, [], is_scanned)
        except Exception:
            return None

    def _fallback_pdf(self, data: bytes, file_name: str) -> ParsedDocument:
        decoded = data.decode("utf-8", errors="ignore")
        strings = [s.replace(r"\(", "(").replace(r"\)", ")") for s in re.findall(r"\((.*?)\)", decoded, re.S)]
        text = "\n".join(strings) if strings else decoded
        chunks = re.split(r"/Type\s*/Page\b", decoded)
        if len(chunks) > 2 and strings:
            pages = [TextBlock(i + 1, "\n".join(re.findall(r"\((.*?)\)", chunk, re.S))) for i, chunk in enumerate(chunks[1:])]
        else:
            pages = [TextBlock(1, text)]
        warnings = ["Used fallback PDF text extraction; install pdfplumber/pypdf for richer parsing."]
        is_scanned = _scanned_heuristic(pages)
        if is_scanned:
            warnings.append("This document appears image-based. OCR extraction will be used and may require review.")
        return ParsedDocument(file_name, pages, text, "fallback_pdf", warnings, [], is_scanned)


class OCRParser:
    """Best-effort OCR pathway, used only when native/table extraction finds
    close to no text (see PDFParser's is_scanned heuristic). Never invoked by
    default for normal documents -- OCR is slow and its output gets a visibly
    lower confidence than native text extraction.
    """
    def parse(self, path: str) -> ParsedDocument | None:
        try:
            import pytesseract
            from pdf2image import convert_from_path
        except Exception:
            return None
        try:
            images = convert_from_path(path)
            pages = [TextBlock(i + 1, pytesseract.image_to_string(img) or "") for i, img in enumerate(images)]
            text = "\n".join(p.text for p in pages)
            if not text.strip():
                return None
            return ParsedDocument(Path(path).name, pages, text, "ocr_tesseract",
                                   ["Extracted via OCR; values should be treated as lower-confidence and reviewed."],
                                   [], True)
        except Exception:
            return None


class DocumentClassifier:
    def classify(self, doc: ParsedDocument) -> str:
        text = doc.raw_text.lower()
        if "annual report" in text or "board's report" in text or "boards report" in text:
            return "annual_report"
        if "investor presentation" in text or ("presentation" in text and "earnings" not in text):
            return "investor_presentation"
        if "earnings release" in text or "press release" in text and ("results" in text or "quarter" in text):
            return "earnings_release"
        if "quarter" in text or re.search(r"\bq[1-4]\b", text):
            return "quarterly_report"
        if "balance sheet" in text or "statement of profit" in text or "financial statements" in text:
            return "financial_statement"
        return "financial_pdf"

class SectionDetector:
    FINANCIAL_HINTS = (
        "revenue", "ebitda", "profit after tax", "cash flow", "balance sheet", "statement of profit",
        "income statement", "profit and loss", "segment information", "financial highlights",
        "key performance indicators", "kpi", "share information", "net sales", "total income",
    )
    def detect(self, doc: ParsedDocument) -> list[TextBlock]:
        blocks = [p for p in doc.pages if any(h in p.text.lower() for h in self.FINANCIAL_HINTS)]
        return blocks or doc.pages

class CandidateExtractor:
    PATTERN = re.compile(
        r"^(Revenue from Operations|Total Revenue|Total Income from Operations|Total Income|Net Sales|"
        r"Income from Operations|Operating Revenue|Revenue|"
        r"Adjusted EBITDA|Operating EBITDA|EBITDA excluding SBC|EBITDA|"
        r"Operating Profit|Profit Before Interest and Tax|EBIT|"
        r"Profit After Tax|Profit for the [Yy]ear|Profit for the [Pp]eriod|Net Profit After Tax|Net Profit|Net Income|PAT|"
        r"Diluted EPS|Basic EPS|EPS|"
        r"Cash Flow from Operating Activities|Net Cash from Operating Activities|Cash Generated from Operations|Operating Cash Flow|CFO|"
        r"Free Cash Flow|FCF|"
        r"Cash and Cash Equivalents|Cash and Bank Balances|Cash|"
        r"Total Borrowings|Gross Debt|Total Debt|Debt|"
        r"ROE|ROIC|Net Worth|Shareholders Equity|Book Value|Shares Outstanding)"
        r"\s*[:|]\s*(-?\(?[\d,.]+\)?%?)",
        re.I | re.M,
    )
    def extract(self, blocks: list[TextBlock]) -> list[CandidateFact]:
        facts = []
        for block in blocks:
            for m in self.PATTERN.finditer(block.text):
                raw = m.group(2).replace(",", "")
                negative = raw.startswith("(") and raw.endswith(")")
                raw = raw.strip("()")
                value = float(raw.rstrip("%")) / (100 if raw.endswith("%") else 1)
                if negative:
                    value = -value
                label = m.group(1)
                adjustment = "Adjusted definition; review comparability." if "adjusted" in label.lower() or "excluding" in label.lower() else None
                confidence = 0.72 if adjustment else 0.9
                facts.append(CandidateFact(label, value, block.page_number, m.group(0), confidence, adjustment, None))
        return facts
