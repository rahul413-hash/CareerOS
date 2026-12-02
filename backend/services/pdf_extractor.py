import pymupdf


class PDFExtractionError(Exception):
    """Custom exception raised when a PDF cannot be read or contains no selectable text."""


def extract_text_from_pdf(file_bytes: bytes) -> str:
    """
    Extract selectable text from a PDF byte stream using PyMuPDF.

    Raises:
        PDFExtractionError: If the document is corrupted, password-protected,
                           empty, or an image-only scan with no selectable text.
    """
    if not file_bytes or len(file_bytes) < 30:
        raise PDFExtractionError(
            "The uploaded file is empty or too small to be a valid PDF document."
        )

    try:
        doc = pymupdf.open(stream=file_bytes, filetype="pdf")
    except Exception as exc:
        raise PDFExtractionError(
            f"Failed to parse PDF document. The file may be damaged or corrupted: {exc!s}"
        )

    try:
        if doc.is_encrypted:
            if not doc.authenticate(""):
                raise PDFExtractionError(
                    "The uploaded PDF is password-protected. Please remove the password protection before uploading."
                )

        if doc.page_count == 0:
            raise PDFExtractionError("The uploaded PDF contains no pages.")

        page_texts = []
        for page_idx in range(doc.page_count):
            page = doc.load_page(page_idx)
            text = page.get_text("text")
            if text:
                page_texts.append(text.strip())

        full_text = "\n\n".join(page_texts).strip()

        if len(full_text) < 15:
            raise PDFExtractionError(
                "Unable to extract readable text from the uploaded PDF. "
                "The file may be a scanned image or screenshot without a selectable text layer. "
                "Please upload a text-based PDF or paste your resume text directly."
            )

        return full_text

    finally:
        doc.close()

