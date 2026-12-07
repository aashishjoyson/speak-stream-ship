"""Menu + order logic for the barista (challenge 05). This file is DONE for you.

Why keep prices in code and not in the prompt? LLMs are bad at arithmetic and they
sometimes invent items. So the LLM only *chooses* (drink, size, milk, add-ons) and this
deterministic code checks the choice and does the maths.
"""

from __future__ import annotations

import json
import time
from dataclasses import asdict, dataclass, field
from pathlib import Path

from rapidfuzz import fuzz, process

ROOT = Path(__file__).resolve().parents[2]
MENU_FILE = ROOT / "data" / "menu.json"
ORDERS_DIR = ROOT / "orders"


class OrderError(ValueError):
    """Raised when the customer asks for something that is not on the menu."""


def load_menu(path: Path = MENU_FILE) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _match(name: str, options: dict[str, str], what: str) -> str:
    """Map what the customer said ('oat', 'large', 'java chip') to a menu key."""
    if not name:
        raise OrderError(f"No {what} given.")
    key = name.strip().lower().replace(" ", "_")
    if key in options:
        return key
    best = process.extractOne(name, options, scorer=fuzz.WRatio)
    if best is None or best[1] < 70:
        raise OrderError(f"'{name}' is not a {what} we have. Options: {', '.join(options.values())}")
    return best[2]


def menu_summary(menu: dict) -> str:
    """Short text the LLM can read out loud."""
    drinks = "; ".join(f"{d['name']} ({d['category']}) Rs {d['price']}" for d in menu["drinks"])
    sizes = ", ".join(f"{v['label']} +{v['extra']}" for v in menu["sizes"].values())
    milks = ", ".join(f"{v['label']} +{v['extra']}" for v in menu["milks"].values())
    adds = ", ".join(f"{v['label']} +{v['extra']}" for v in menu["add_ons"].values())
    return (
        f"Drinks (tall price): {drinks}. Sizes: {sizes}. Milks: {milks}. "
        f"Add-ons: {adds}. All prices in rupees."
    )


@dataclass
class LineItem:
    drink: str
    size: str
    milk: str
    add_ons: list[str]
    quantity: int
    unit_price: int

    @property
    def total(self) -> int:
        return self.unit_price * self.quantity

    def spoken(self) -> str:
        extras = f" with {', '.join(self.add_ons)}" if self.add_ons else ""
        return f"{self.quantity} {self.size} {self.drink} with {self.milk}{extras}"


@dataclass
class Order:
    menu: dict
    items: list[LineItem] = field(default_factory=list)
    customer_name: str = ""
    placed: bool = False

    def add(
        self,
        drink: str,
        size: str = "tall",
        milk: str = "regular",
        add_ons: list[str] | None = None,
        quantity: int = 1,
    ) -> LineItem:
        m = self.menu
        drinks = {d["id"]: d["name"] for d in m["drinks"]}
        drink_id = _match(drink, drinks, "drink")
        size_id = _match(size or "tall", {k: v["label"] for k, v in m["sizes"].items()}, "size")
        milk_id = _match(milk or "regular", {k: v["label"] for k, v in m["milks"].items()}, "milk")
        addon_ids = [
            _match(a, {k: v["label"] for k, v in m["add_ons"].items()}, "add-on") for a in (add_ons or [])
        ]
        if not 1 <= int(quantity) <= 10:
            raise OrderError("Quantity must be between 1 and 10.")
        base = next(d["price"] for d in m["drinks"] if d["id"] == drink_id)
        unit = (
            base
            + m["sizes"][size_id]["extra"]
            + m["milks"][milk_id]["extra"]
            + sum(m["add_ons"][a]["extra"] for a in addon_ids)
        )
        item = LineItem(
            drink=drinks[drink_id],
            size=m["sizes"][size_id]["label"].split(" ")[0],
            milk=m["milks"][milk_id]["label"],
            add_ons=[m["add_ons"][a]["label"] for a in addon_ids],
            quantity=int(quantity),
            unit_price=unit,
        )
        self.items.append(item)
        return item

    def remove(self, index: int) -> LineItem:
        if not 1 <= index <= len(self.items):
            raise OrderError(f"There is no item number {index}.")
        return self.items.pop(index - 1)

    @property
    def total(self) -> int:
        return sum(i.total for i in self.items)

    def summary(self) -> str:
        if not self.items:
            return "The order is empty."
        lines = "; ".join(f"{n}. {i.spoken()} - Rs {i.total}" for n, i in enumerate(self.items, 1))
        return f"{lines}. Total Rs {self.total}."

    def place(self, customer_name: str) -> dict:
        if not self.items:
            raise OrderError("Cannot place an empty order.")
        self.customer_name = customer_name.strip() or "Guest"
        self.placed = True
        ticket = {
            "order_id": f"SB-{int(time.time()) % 100000:05d}",
            "customer": self.customer_name,
            "items": [asdict(i) | {"line_total": i.total} for i in self.items],
            "total_inr": self.total,
            "placed_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        }
        ORDERS_DIR.mkdir(exist_ok=True)
        (ORDERS_DIR / f"{ticket['order_id']}.json").write_text(json.dumps(ticket, indent=2), encoding="utf-8")
        return ticket
