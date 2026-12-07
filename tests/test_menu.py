import json

import pytest

from tools import menu as menu_mod
from tools.menu import Order, OrderError, load_menu, menu_summary


@pytest.fixture
def order():
    return Order(menu=load_menu())


def test_price_adds_size_milk_and_add_ons(order):
    item = order.add("caramel macchiato", size="venti", milk="oat", add_ons=["extra shot"])
    assert item.unit_price == 320 + 70 + 60 + 50


def test_fuzzy_names_from_speech(order):
    item = order.add("java chip frapuccino", size="Grande", milk="almond milk")
    assert item.drink == "Java Chip Frappuccino" and item.milk == "Almond milk"


def test_quantity_and_total(order):
    order.add("americano", quantity=2)
    order.add("cappuccino")
    assert order.total == 230 * 2 + 270
    assert "Total Rs 730" in order.summary()


def test_rejects_items_not_on_menu(order):
    with pytest.raises(OrderError, match="not a drink"):
        order.add("pumpkin spice latte with gold flakes and unicorn dust")


def test_cannot_place_empty_order(order):
    with pytest.raises(OrderError):
        order.place("Asha")


def test_place_writes_ticket(order, tmp_path, monkeypatch):
    monkeypatch.setattr(menu_mod, "ORDERS_DIR", tmp_path)
    order.add("cold brew", size="tall")
    ticket = order.place("Asha")
    saved = json.loads((tmp_path / f"{ticket['order_id']}.json").read_text())
    assert saved["total_inr"] == 290 and saved["customer"] == "Asha"


def test_menu_summary_mentions_everything():
    text = menu_summary(load_menu())
    assert "Oat milk" in text and "Venti" in text and "Caffe Latte" in text
