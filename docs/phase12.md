# Local document intake
Use only trusted synthetic fixtures. Install pypdf and phase 11, build the index.
Run from the root with PYTHONPATH=src. Preview first, then quote.

```sh
uv run python scripts/check_documents.py
uv run python -m order_assistant.documents examples/phase12/request.eml
uv run python -m order_assistant.documents examples/phase12/attached.eml --quote --email purchasing@example.com
```

UTF-8 TXT, text PDFs and plain EML with at most one PDF attachment.
For attachments the body must be empty, "See attached." or "Tarjouspyyntö liitteenä."
Only the selected text enters the phase 10 workflow with phase 11 policy retrieval.
Subject and sender are metadata. Check the original document manually. Sender
comparison does not authenticate anyone. Use delivery_summary for display.
The original advisory stays in the trace for diagnosis.
No HTML, OCR, mailbox access, PDF generation, sandboxed parsing or comprehensive
prompt injection protection. Mixed scanned and text content can be incomplete.
5 MB, five pages, 800 normalized characters. Logs may contain customer data.
