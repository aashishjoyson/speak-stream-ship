"""Reference solution for challenge 05. Copy over src/barista.py if you are stuck:

    Windows:      copy solutions\\05-barista\\barista.py src\\barista.py
    macOS/Linux:  cp solutions/05-barista/barista.py src/barista.py
    (and the same for barista.md -> src/prompts/barista.md)
"""

from __future__ import annotations

import json
import logging

from livekit.agents import RunContext, function_tool

from config import Settings
from pipeline import PipelineAgent
from tools.menu import Order, OrderError, load_menu, menu_summary

log = logging.getLogger("barista")


class Barista(PipelineAgent):
    def __init__(self, instructions: str, settings: Settings) -> None:
        super().__init__(instructions=instructions, settings=settings)
        self.menu = load_menu()
        self.order = Order(menu=self.menu)

    @function_tool
    async def get_menu(self, context: RunContext) -> str:
        """Get the full menu with prices, sizes, milk options and add-ons.
        Call this before recommending or pricing anything."""
        return menu_summary(self.menu)

    @function_tool
    async def add_drink(
        self,
        context: RunContext,
        drink: str,
        size: str = "tall",
        milk: str = "regular",
        add_ons: list[str] | None = None,
        quantity: int = 1,
    ) -> str:
        """Add a drink to the customer's order once they have chosen it.

        Args:
            drink: drink name from the menu, e.g. "Caffe Latte"
            size: tall, grande or venti
            milk: regular, skim, oat, almond or soy
            add_ons: optional extras, e.g. ["extra shot", "caramel syrup"]
            quantity: how many of this exact drink
        """
        try:
            item = self.order.add(drink, size, milk, add_ons, quantity)
        except OrderError as err:
            return f"Could not add it: {err}"
        log.info("added %s (Rs %s)", item.spoken(), item.total)
        return f"Added {item.spoken()} for Rs {item.total}. Order total so far: Rs {self.order.total}."

    @function_tool
    async def remove_drink(self, context: RunContext, item_number: int) -> str:
        """Remove an item when the customer changes their mind.

        Args:
            item_number: position in the order, starting at 1 (see review_order)
        """
        try:
            item = self.order.remove(item_number)
        except OrderError as err:
            return str(err)
        return f"Removed {item.spoken()}. New total: Rs {self.order.total}."

    @function_tool
    async def review_order(self, context: RunContext) -> str:
        """Read back everything in the order with the total. Call before placing the order."""
        return self.order.summary()

    @function_tool
    async def place_order(self, context: RunContext, customer_name: str) -> str:
        """Place the order. ONLY call after the customer has clearly confirmed the summary.

        Args:
            customer_name: the name to write on the cup
        """
        try:
            ticket = self.order.place(customer_name)
        except OrderError as err:
            return str(err)
        log.info("ORDER PLACED\n%s", json.dumps(ticket, indent=2))
        print("\n  ===== ORDER TICKET =====\n" + json.dumps(ticket, indent=2) + "\n")
        return (
            f"Order {ticket['order_id']} placed for {ticket['customer']}. "
            f"Total Rs {ticket['total_inr']}. It will be ready in about five minutes."
        )
