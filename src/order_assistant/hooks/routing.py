"""Control specialist delegation in the orchestrator."""

from strands.hooks import (
    AfterToolsEvent,
    BeforeToolsEvent,
    HookProvider,
    HookRegistry,
)


class SingleDelegation(HookProvider):
    """Allow one specialist per request and return its text unchanged."""

    def register_hooks(self, registry: HookRegistry) -> None:
        registry.add_callback(BeforeToolsEvent, self.before)
        registry.add_callback(AfterToolsEvent, self.after)

    def before(self, event: BeforeToolsEvent) -> None:
        calls = [
            block["toolUse"]
            for block in event.message["content"]
            if "toolUse" in block
        ]

        allowed = {
            "ask_inventory_agent",
            "ask_order_intake_agent",
        }

        if len(calls) != 1 or calls[0]["name"] not in allowed:
            event.cancel = "Expected exactly one allowed specialist."

    def after(self, event: AfterToolsEvent) -> None:
        event.end_turn = (
            "Specialist request failed. Please review the request."
        )

        blocks = event.message["content"]

        if len(blocks) != 1:
            return

        result = blocks[0].get("toolResult", {})

        if result.get("status") != "success":
            return

        content = result.get("content", [])

        if len(content) == 1:
            text = content[0].get("text")

            if isinstance(text, str) and text.strip():
                event.end_turn = text
