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
class ParsedDocument:
    file_name: str
    pages: list[TextBlock]
    raw_text: str
    parser: str
    warnings: list[str] = field(default_factory=list)

@dataclass
class CandidateFact:
    label: str
    value: float
    page_number: int
    source_text: str
    confidence: float
    adjustment_notes: str | None = None
    normalization_notes: str | None = None

class PDFParser:
    """Page-aware PDF parser with graceful fallback for local/offline testing.

    Uses pypdf when available. If not available or the file is a text-backed
    fixture/minimal PDF, it extracts readable text from bytes and preserves page
    boundaries using form-feed markers or simple PDF page-object separators.
    """
    def parse(self, path: str) -> ParsedDocument:
        file_name = Path(path).name
        data = Path(path).read_bytes()
        is_real_pdf = data[:5] == b"%PDF-"
        if is_real_pdf:
            try:
                from pypdf import PdfReader
                reader = PdfReader(path)
                pages = [TextBlock(i + 1, page.extract_text() or "") for i, page in enumerate(reader.pages)]
                text = "\n".join(p.text for p in pages)
                if text.strip():
                    return ParsedDocument(file_name, pages, text, "pypdf")
            except Exception:
                pass
        decoded = data.decode("utf-8", errors="ignore")
        warnings: list[str] = []
        # Minimal PDF/text fallback: recover strings in parentheses and normal text fixtures.
        if is_real_pdf:
            strings = [s.replace(r"\(", "(").replace(r"\)", ")") for s in re.findall(r"\((.*?)\)", decoded, re.S)]
            text = "\n".join(strings) if strings else decoded
            chunks = re.split(r"/Type\s*/Page\b", decoded)
            if len(chunks) > 2 and strings:
                pages = [TextBlock(i + 1, "\n".join(re.findall(r"\((.*?)\)", chunk, re.S))) for i, chunk in enumerate(chunks[1:])]
            else:
                pages = [TextBlock(1, text)]
            warnings.append("Used fallback PDF text extraction; install pypdf for richer parsing.")
            return ParsedDocument(file_name, pages, text, "fallback_pdf", warnings)
        parts = decoded.split("\f")
        pages = [TextBlock(i + 1, part) for i, part in enumerate(parts)]
        return ParsedDocument(file_name, pages, decoded, "text_fixture", warnings)

class DocumentClassifier:
    def classify(self, doc: ParsedDocument) -> str:
        text = doc.raw_text.lower()
        if "annual report" in text or "board's report" in text: return "annual_report"
        if "investor presentation" in text or "presentation" in text: return "investor_presentation"
        if "quarter" in text or re.search(r"\bq[1-4]\b", text): return "quarterly_report"
        return "financial_pdf"

class SectionDetector:
    FINANCIAL_HINTS = ("revenue", "ebitda", "profit after tax", "cash flow", "balance sheet", "statement of profit")
    def detect(self, doc: ParsedDocument) -> list[TextBlock]:
        blocks = [p for p in doc.pages if any(h in p.text.lower() for h in self.FINANCIAL_HINTS)]
        return blocks or doc.pages

class CandidateExtractor:
    PATTERN = re.compile(r"^(Revenue from Operations|Total Revenue|Revenue|Adjusted EBITDA|Operating EBITDA|EBITDA excluding SBC|EBITDA|EBIT|PAT|Profit after tax|EPS|Operating Cash Flow|CFO|Free Cash Flow|FCF|Cash|Cash and cash equivalents|Total Debt|Debt|ROE|ROIC|Book Value|Shares Outstanding)\s*[:|]\s*(-?[\d,.]+%?)", re.I|re.M)
    def extract(self, blocks: list[TextBlock]) -> list[CandidateFact]:
        facts=[]
        for block in blocks:
            for m in self.PATTERN.finditer(block.text):
                raw=m.group(2).replace(",", "")
                value=float(raw.rstrip("%"))/(100 if raw.endswith("%") else 1)
                label=m.group(1)
                adjustment = "Adjusted definition; review comparability." if "adjusted" in label.lower() or "excluding" in label.lower() else None
                confidence = 0.72 if adjustment else 0.9
                facts.append(CandidateFact(label, value, block.page_number, m.group(0), confidence, adjustment, None))
        return facts
