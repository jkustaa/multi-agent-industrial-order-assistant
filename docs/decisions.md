# Local operator decisions

Run one FastAPI worker on loopback with synthetic data. Drafts are held in memory
for up to 30 minutes and 100 entries. Restarting clears them. The random decision
ID acts as a capability. This demo trusts local callers and records local_operator.
There is no user authentication or independent proof of customer consent.

POST /v1/decisions/{key} accepts action reject, or action approve with confirmed
true, street and a five-digit Finnish postal code. Rejection and editing invalidate
the pending ID. The operator checks customer acceptance and the delivery address.
An approval uses BEGIN IMMEDIATE and rechecks the customer, current price validity,
discount, stock and totals. One transaction inserts the order, lines, delivery,
audit record and stock reservations. Duplicate submissions for the same ID fail.
A fresh quote has its own identity. Check persisted orders after a lost response.

orders.total_cents stores discounted goods. deliveries.delivery_cost_cents stores
net freight. audit_events.details contains the VAT and gross total snapshot.
Reservation reduces available stock and leaves quantity_on_hand unchanged.
The downloaded quote JSON describes the original draft. Rejections are transient.
