"""One local file per quotation. Keep uploaded names out of filesystem paths."""

from pathlib import Path
from tempfile import TemporaryDirectory

from order_assistant.documents import LIMIT, read


def extract_upload(name: str, data: bytes, email: str):
    suffix = Path(name).suffix.lower()
    if suffix not in {".pdf", ".eml", ".txt"}:
        raise ValueError("Choose a PDF, EML or TXT file.")
    if not 0 < len(data) <= LIMIT:
        raise ValueError("Choose a non-empty file up to 5 MB.")
    with TemporaryDirectory() as folder:
        path = Path(folder) / ("request" + suffix)
        path.write_bytes(data)
        try:
            text, source = read(path)
        except Exception as exc:
            raise ValueError("Cannot read this file safely. Check its format and content.") from exc
    if "sender_claim" in source and source["sender_claim"].casefold() != email.strip().casefold():
        raise ValueError("The sender differs from the customer email. Verify both addresses.")
    source["filename"] = Path(name).name
    return text, source
