import re
from io import BytesIO
from urllib.parse import urlparse

import fitz
from pypdf import PdfReader, PdfWriter


URL_PATTERN = re.compile(r"https?://[^\s<>\"]+", re.IGNORECASE)


def extract_links(data: bytes) -> list[dict]:
    """Extract both embedded PDF links and printed HTTP URLs."""
    document = fitz.open(stream=data, filetype="pdf")
    found: dict[str, dict] = {}
    for page_number, page in enumerate(document, start=1):
        for link in page.get_links():
            uri = link.get("uri")
            if uri and uri.lower().startswith(("http://", "https://")):
                found.setdefault(uri, {"url": uri, "page": page_number, "kind": "embedded"})
        for match in URL_PATTERN.findall(page.get_text("text")):
            url = match.rstrip(".,);]")
            found.setdefault(url, {"url": url, "page": page_number, "kind": "printed"})
    document.close()
    return [found[url] | {"domain": urlparse(url).hostname or ""} for url in found]


def inspect_pdf(data: bytes, max_pages: int) -> tuple[int, str]:
    try:
        document = fitz.open(stream=data, filetype="pdf")
        if document.page_count == 0:
            raise ValueError("This PDF has no pages.")
        if document.page_count > max_pages:
            raise ValueError(f"PDF exceeds the {max_pages}-page limit.")
        text = "\n\n".join(page.get_text("text") for page in document)
        document.close()
        return len(PdfReader(BytesIO(data)).pages), text.strip()
    except (fitz.FileDataError, fitz.EmptyFileError, Exception) as exc:
        if isinstance(exc, ValueError):
            raise
        raise ValueError("The uploaded file is not a readable PDF.") from exc


def summarize(text: str, max_sentences: int = 6) -> str:
    clean = re.sub(r"\s+", " ", text).strip()
    if not clean:
        return "No selectable text was found. This document may contain scanned pages; run OCR before summarizing."
    sentences = re.split(r"(?<=[.!?])\s+", clean)
    useful = [sentence for sentence in sentences if len(sentence.split()) > 4]
    if not useful:
        useful = sentences
    selected = useful[:max_sentences]
    return "\n".join(f"• {sentence[:600]}" for sentence in selected)


def answer_document_question(text: str, question: str) -> str:
    clean = re.sub(r"\s+", " ", text).strip()
    if not clean:
        return "I couldn't find selectable text in this PDF. It may need OCR first."
    terms = {term.lower() for term in re.findall(r"[A-Za-z0-9]{4,}", question)}
    sentences = re.split(r"(?<=[.!?])\s+", clean)
    scored = sorted(
        ((sum(term in sentence.lower() for term in terms), index, sentence) for index, sentence in enumerate(sentences)),
        key=lambda item: (-item[0], item[1]),
    )
    matches = [sentence.strip() for score, _, sentence in scored if score > 0][:4]
    if not matches:
        return "I couldn't find a direct match in the document. Try asking about a specific topic or phrase."
    return "\n".join(f"• {sentence[:800]}" for sentence in matches)


def create_booklet(data: bytes) -> bytes:
    reader = PdfReader(BytesIO(data))
    writer = PdfWriter()
    page_count = len(reader.pages)
    padded_count = ((page_count + 3) // 4) * 4
    pages = list(reader.pages)
    for _ in range(padded_count - page_count):
        pages.append(None)
    sheet_order: list[tuple[int | None, int | None]] = []
    left, right = 0, len(pages) - 1
    while left < right:
        sheet_order.append((pages[right], pages[left]))
        sheet_order.append((pages[left + 1], pages[right - 1]))
        left += 2
        right -= 2
    # pypdf's page merge requires real pages; blank indices are rendered as blank sheets.
    from pypdf import PageObject

    width = float(reader.pages[0].mediabox.width)
    height = float(reader.pages[0].mediabox.height)
    for first, second in sheet_order:
        sheet = PageObject.create_blank_page(width=width * 2, height=height)
        for slot, original in enumerate((first, second)):
            if original is not None:
                sheet.merge_translated_page(original, width * slot, 0)
        writer.add_page(sheet)
    output = BytesIO()
    writer.write(output)
    return output.getvalue()
