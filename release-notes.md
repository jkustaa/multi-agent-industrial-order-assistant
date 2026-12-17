## Optional hybrid quotation workflow

The local form now offers Hybrid alongside the existing multi-agent default.
Hybrid checks the whole source before pricing. Quantity, product or destination
conflicts require review. Reviews carry neither a price nor an approval key.

The local Qwen2.5 3B regression run met 30/30 targets, including seven
drafts, eight reviews and fifteen deliberate blocks. The four previous
misses now return the expected stock or catalog review. Raw model extraction
remained 9/15. The same cases were used during development.

[Failure analysis, measured data and limitations](https://github.com/jkustaa/multi-agent-industrial-order-assistant/blob/v1.3.0/docs/hybrid.md)
