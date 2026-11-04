import requests
from pypdf import PdfReader
import io


def read_pdf_from_url(url, max_pages=15, timeout=12):
    if not url:
        return ""
    try:
        headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}
        response = requests.get(url, headers=headers, timeout=timeout)
        if response.status_code != 200:
            return ""

        pdf = PdfReader(io.BytesIO(response.content))
        text = ""
        for i, page in enumerate(pdf.pages):
            if i >= max_pages:
                break
            page_text = page.extract_text()
            if page_text:
                text += page_text + "\n"

        return text
    except Exception as e:
        print(f"Failed to read PDF from {url}: {e}")
        return ""