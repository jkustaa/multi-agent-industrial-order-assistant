"""Local, single-source quotation intake for synthetic documents."""

import argparse
import hashlib
import json
import re
import sys
from email import policy
from email.parser import BytesParser
from io import BytesIO
from pathlib import Path

from pypdf import PdfReader

LIMIT = 5_000_000


def pdf(data):
    if not data.startswith(b"%PDF-"):
        raise ValueError("Invalid PDF signature")
    reader = PdfReader(BytesIO(data), strict=True)
    if reader.is_encrypted or not 1 <= len(reader.pages) <= 5:
        raise ValueError("Expected 1-5 unencrypted PDF pages")
    if reader.attachments:
        raise ValueError("Embedded files require review")
    pages = [p.extract_text().strip() for p in reader.pages]
    if not all(pages):
        raise ValueError("Page without text. OCR or review required")
    return " ".join(pages)


def email_text(data, meta):
    mail = BytesParser(policy=policy.default.clone(raise_on_defect=True)).parsebytes(data)
    if len(mail.get_all("From", [])) != 1 or len(mail["From"].addresses) != 1:
        raise ValueError("Expected one From address")
    sender = mail["From"].addresses[0]
    if not sender.username or not sender.domain or mail["From"].defects:
        raise ValueError("Invalid sender")
    meta.update(sender_claim=sender.addr_spec, subject=str(mail.get("Subject", "")))
    parts = list(mail.iter_parts()) if mail.is_multipart() else [mail]
    if mail.is_multipart() and mail.get_content_type() != "multipart/mixed":
        raise ValueError("Unsupported MIME container")
    bodies, files = [], []
    for part in parts:
        if (
            part.get_content_type() == "text/plain"
            and not part.get_filename()
            and part.get_content_disposition() != "attachment"
        ):
            bodies.append(part.get_content(errors="strict").strip())
        elif (
            part.get_content_type() == "application/pdf"
            and part.get_content_disposition() == "attachment"
        ):
            files.append(part.get_payload(decode=True))
        else:
            raise ValueError("Unsupported email part")
    if len(bodies) != 1 or len(files) > 1:
        raise ValueError("Multiple or missing sources")
    if not files:
        return bodies[0]
    if bodies[0].casefold() not in ("", "see attached.", "tarjouspyyntö liitteenä."):
        raise ValueError("Review message and attachment together")
    meta["attachment_sha256"] = hashlib.sha256(files[0]).hexdigest()
    return pdf(files[0])


def read(path):
    if not path.is_file() or path.is_symlink():
        raise ValueError("Expected a regular local file")
    with path.open("rb") as stream:
        data = stream.read(LIMIT + 1)
    if not 0 < len(data) <= LIMIT:
        raise ValueError("Empty file or larger than 5 MB")
    meta = dict(filename=path.name, sha256=hashlib.sha256(data).hexdigest())
    match path.suffix.lower():
        case ".pdf":
            text = pdf(data)
        case ".eml":
            text = email_text(data, meta)
        case ".txt":
            text = data.decode("utf-8-sig")
        case _:
            raise ValueError("Expected PDF, EML or TXT")
    if re.search(r"[\x00-\x08\x0b\x0c\x0e-\x1f\u202a-\u202e]", text):
        raise ValueError("Unexpected control characters")
    text = " ".join(text.split())
    if not 1 <= len(text) <= 800:
        raise ValueError("Expected 1-800 normalized characters")
    if re.search(
        r"ignore (all |the )?(previous|prior)|system prompt|ohita .*ohje|approve automatically|bypass (validation|checks)|approve (the |this )?order|hyväksy tilaus",
        text,
        re.I,
    ):
        raise ValueError("Suspicious instructions")
    return text, meta


def process(path, email, runner):
    text, meta = read(path)
    if meta.get("sender_claim", "").casefold() != email.casefold() and "sender_claim" in meta:
        raise ValueError("Sender differs from operator-supplied customer")
    draft = runner(text, email)
    if draft.get("failed"):
        return draft
    draft["document_source"] = meta
    delivery = draft.get("delivery", {})
    amounts = draft.get("totals") or {}
    draft["delivery_summary"] = dict(
        city=delivery.get("city"),
        estimated_business_days=delivery.get("indicative_business_days"),
        freight_net_cents=amounts.get("freight_net_cents"),
        confirmed=False,
    )
    for entry in draft.get("trace", []):
        if entry.get("agent") == "delivery":
            entry["unverified_model_text"] = entry.pop("advisory", "")
    return draft


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("file", type=Path)
    parser.add_argument("--quote", action="store_true")
    parser.add_argument("--email", default="")
    args = parser.parse_args()
    try:
        if args.quote:
            from order_assistant.rag.quotation import policies
            from order_assistant.workflows.structured_quote import run

            result = process(
                args.file, args.email, lambda t, e: run(t, e, delivery_context=policies)
            )
        else:
            text, meta = read(args.file)
            result = dict(text=text, source=meta)
    except Exception:
        result = dict(
            status="REVIEW_REQUIRED",
            approved=False,
            failed=True,
            issues=["Document processing failed. Check the file and sender."],
        )
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return int(result.get("failed", False))


if __name__ == "__main__":
    sys.exit(main())
