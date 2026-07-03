"""Explore raw PDF text extraction for parser development."""
import pdfplumber
from pathlib import Path

fixtures = Path(__file__).parent.parent / "fixtures"
for pdf in sorted(fixtures.iterdir()):
    if pdf.suffix.lower() != ".pdf":
        continue
    print("=" * 80)
    print(f"FILE: {pdf.name}")
    print("=" * 80)
    with pdfplumber.open(pdf) as doc:
        for i, page in enumerate(doc.pages):
            print(f"--- Page {i + 1} ---")
            text = page.extract_text() or ""
            print(text)
            print()
