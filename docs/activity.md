# Live quotation activity

POST /v1/quotations/stream accepts the same JSON as POST /v1/quotations.
Each NDJSON line contains an event, a draft or an error code. Validate the
final record even when HTTP returns 200. Request validation can return HTTP 422.

The stream runs the existing handler in a thread with a request-scoped queue.
A single worker lock covers both routes. Disconnecting leaves computation running.
Events measure elapsed seconds from request processing start. Each agent row
shows its latest observed invocation. A dash means no event was received.
Inventory may run once per SKU. Tool events wrap Python actions. Finished means
a call returned. The draft determines the business outcome.

The event log omits arguments, model text and token counts. Context propagation
into SDK tool threads depends on the runtime. Check tool visibility on live runs.
Activity is session-local and has no persistent audit storage.
