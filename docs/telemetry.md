# API telemetry

Run Uvicorn with --no-access-log and one worker. The default access log
can expose decision identifiers in paths. Application events use route templates,
a server-generated X-Request-ID and JSON messages in the Uvicorn console.
Inspect quote_result and stream_error in addition to http_finished.
The HTTP response can begin with 200 before the worker encounters a failure.
Validation failures return generic 422 responses. API responses use no-store.

This local demo has no authentication. Keep it on loopback. Existing dependency
and tool console output is separate and can include product information.
Logs are transient. SQLite committed-order audit records remain persistent.

## Phase 16C verification

On macOS, 75 tests passed and the opt-in live test was skipped.
The orders endpoint and the downloaded confirmation agreed on quantity 1,
unit EUR 89.90, discount EUR 4.50, freight EUR 39.00, VAT EUR 31.72 and
total EUR 156.12. This was one synthetic order.
