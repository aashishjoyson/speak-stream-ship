"""CHALLENGE 05 - your Starbucks barista.  Turn on with PERSONA=barista in .env.

What you write:
  1. src/prompts/barista.md  - the personality and the rules of taking an order
  2. the three TODO tools below (each one is 2-5 lines; tools/menu.py does the hard work)

The LLM reads each tool's NAME, DOCSTRING and ARGUMENT TYPES to decide when to call it.
Write docstrings for the LLM, not for humans: say WHEN to call it and WHAT each argument means.

Stuck? Peek at solutions/05-barista/barista.py.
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
        # TODO 1: add the drink with self.order.add(...) and return a short confirmation
        #         that includes the item price and the running total (self.order.total).
        #         If the customer asked for something not on the menu, self.order.add raises
        #         OrderError: catch it and return its message so the LLM can explain.
        return "TODO: add_drink is not implemented yet. Tell the customer the tool is not ready."

    @function_tool
    async def review_order(self, context: RunContext) -> str:
        """Read back everything in the order with the total. Call before placing the order."""
        # TODO 2: return self.order.summary()
        return "TODO: review_order is not implemented yet."

    @function_tool
    async def place_order(self, context: RunContext, customer_name: str) -> str:
        """Place the order. ONLY call after the customer has clearly confirmed the summary.

        Args:
            customer_name: the name to write on the cup
        """
        # TODO 3: ticket = self.order.place(customer_name)
        #         print it so you can see it in the terminal: log.info(json.dumps(ticket, indent=2))
        #         return a sentence with the order id and the total
        _ = (json, OrderError)  # remove this line when you implement the TODOs
        return "TODO: place_order is not implemented yet."
