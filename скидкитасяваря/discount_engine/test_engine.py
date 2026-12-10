import unittest
from datetime import date
from decimal import Decimal
from models import Product, CartItem, Customer, Order, DiscountContext
from discounts import (
    PercentDiscount,
    FixedDiscount,
    ThreeForTwoDiscount,
    LoyaltyDiscount,
    FreeDeliveryDiscount,
    FirstOrderDiscount,
    PromoCodeDiscount,
    round_money,
)
from engine import PricingEngine


def make_order(items, customer, promo=None, delivery="0.00", created=None):
    if created is None:
        created = date(2024, 1, 20)
    return Order("o1", customer, items, promo, created, Decimal(delivery))


def make_customer(first=False, last=None):
    return Customer("c1", last, first)


class TestPercent(unittest.TestCase):
    def test_applies(self):
        p = Product("1", "A", Decimal("100.00"), "X")
        order = make_order([CartItem(p, 2)], make_customer())
        ctx = DiscountContext(order)
        ctx.items_total = Decimal("200.00")
        d = PercentDiscount("P", 10)
        res = d.apply(ctx)
        self.assertIsNotNone(res)
        self.assertEqual(ctx.items_total, Decimal("180.00"))

    def test_zero_total(self):
        p = Product("1", "A", Decimal("0.00"), "X")
        order = make_order([CartItem(p, 1)], make_customer())
        ctx = DiscountContext(order)
        ctx.items_total = Decimal("0.00")
        d = PercentDiscount("P", 10)
        self.assertIsNone(d.apply(ctx))


class TestFixed(unittest.TestCase):
    def test_applies(self):
        p = Product("1", "A", Decimal("100.00"), "X")
        order = make_order([CartItem(p, 10)], make_customer())
        ctx = DiscountContext(order)
        ctx.items_total = Decimal("1000.00")
        d = FixedDiscount("F", 200, 500)
        res = d.apply(ctx)
        self.assertIsNotNone(res)
        self.assertEqual(ctx.items_total, Decimal("800.00"))

    def test_below_threshold(self):
        p = Product("1", "A", Decimal("100.00"), "X")
        order = make_order([CartItem(p, 1)], make_customer())
        ctx = DiscountContext(order)
        ctx.items_total = Decimal("100.00")
        d = FixedDiscount("F", 200, 500)
        self.assertIsNone(d.apply(ctx))


class TestThreeForTwo(unittest.TestCase):
    def test_applies(self):
        a = Product("1", "A", Decimal("100.00"), "X")
        b = Product("2", "B", Decimal("50.00"), "X")
        order = make_order([CartItem(a, 2), CartItem(b, 2)], make_customer())
        ctx = DiscountContext(order)
        ctx.items_total = Decimal("300.00")
        d = ThreeForTwoDiscount("3x2", "X")
        res = d.apply(ctx)
        self.assertIsNotNone(res)
        self.assertEqual(res[1], Decimal("50.00"))

    def test_not_enough(self):
        a = Product("1", "A", Decimal("100.00"), "X")
        order = make_order([CartItem(a, 2)], make_customer())
        ctx = DiscountContext(order)
        ctx.items_total = Decimal("200.00")
        d = ThreeForTwoDiscount("3x2", "X")
        self.assertIsNone(d.apply(ctx))


class TestLoyalty(unittest.TestCase):
    def test_applies(self):
        p = Product("1", "A", Decimal("100.00"), "X")
        order = make_order([CartItem(p, 2)], make_customer(last=date(2023, 12, 25)))
        ctx = DiscountContext(order)
        ctx.items_total = Decimal("200.00")
        d = LoyaltyDiscount("L", 5, 30)
        res = d.apply(ctx)
        self.assertIsNotNone(res)
        self.assertEqual(ctx.items_total, Decimal("190.00"))

    def test_too_long(self):
        p = Product("1", "A", Decimal("100.00"), "X")
        order = make_order([CartItem(p, 2)], make_customer(last=date(2023, 1, 1)))
        ctx = DiscountContext(order)
        ctx.items_total = Decimal("200.00")
        d = LoyaltyDiscount("L", 5, 30)
        self.assertIsNone(d.apply(ctx))

    def test_future_date(self):
        p = Product("1", "A", Decimal("100.00"), "X")
        order = make_order([CartItem(p, 2)], make_customer(last=date(2024, 2, 1)))
        ctx = DiscountContext(order)
        ctx.items_total = Decimal("200.00")
        d = LoyaltyDiscount("L", 5, 30)
        self.assertIsNone(d.apply(ctx))

    def test_exactly_30_days(self):
        p = Product("1", "A", Decimal("100.00"), "X")
        order = make_order([CartItem(p, 2)], make_customer(last=date(2023, 12, 21)))
        ctx = DiscountContext(order)
        ctx.items_total = Decimal("200.00")
        d = LoyaltyDiscount("L", 5, 30)
        res = d.apply(ctx)
        self.assertIsNotNone(res)


class TestFreeDelivery(unittest.TestCase):
    def test_applies(self):
        p = Product("1", "A", Decimal("100.00"), "X")
        order = make_order([CartItem(p, 10)], make_customer(), delivery="100.00")
        ctx = DiscountContext(order)
        ctx.items_total = Decimal("1000.00")
        d = FreeDeliveryDiscount("FD", 500)
        res = d.apply(ctx)
        self.assertIsNotNone(res)
        self.assertEqual(ctx.delivery_cost, Decimal("0"))

    def test_not_strictly_greater(self):
        p = Product("1", "A", Decimal("100.00"), "X")
        order = make_order([CartItem(p, 5)], make_customer(), delivery="100.00")
        ctx = DiscountContext(order)
        ctx.items_total = Decimal("500.00")
        d = FreeDeliveryDiscount("FD", 500)
        self.assertIsNone(d.apply(ctx))


class TestFirstOrder(unittest.TestCase):
    def test_applies(self):
        p = Product("1", "A", Decimal("100.00"), "X")
        order = make_order([CartItem(p, 2)], make_customer(first=True))
        ctx = DiscountContext(order)
        ctx.items_total = Decimal("200.00")
        d = FirstOrderDiscount("FO")
        res = d.apply(ctx)
        self.assertIsNotNone(res)
        self.assertEqual(ctx.items_total, Decimal("180.00"))

    def test_not_first(self):
        p = Product("1", "A", Decimal("100.00"), "X")
        order = make_order([CartItem(p, 2)], make_customer(first=False))
        ctx = DiscountContext(order)
        ctx.items_total = Decimal("200.00")
        d = FirstOrderDiscount("FO")
        self.assertIsNone(d.apply(ctx))


class TestPromo(unittest.TestCase):
    def test_percent(self):
        p = Product("1", "A", Decimal("100.00"), "X")
        order = make_order([CartItem(p, 2)], make_customer(), promo="CODE")
        ctx = DiscountContext(order)
        ctx.items_total = Decimal("200.00")
        d = PromoCodeDiscount("P", "CODE", "percent", 10, None, True)
        res = d.apply(ctx)
        self.assertIsNotNone(res)
        self.assertEqual(ctx.items_total, Decimal("180.00"))

    def test_unknown(self):
        p = Product("1", "A", Decimal("100.00"), "X")
        order = make_order([CartItem(p, 2)], make_customer(), promo="WRONG")
        ctx = DiscountContext(order)
        ctx.items_total = Decimal("200.00")
        d = PromoCodeDiscount("P", "CODE", "percent", 10, None, True)
        self.assertIsNone(d.apply(ctx))

    def test_expired(self):
        p = Product("1", "A", Decimal("100.00"), "X")
        order = make_order([CartItem(p, 2)], make_customer(), promo="CODE")
        ctx = DiscountContext(order)
        ctx.items_total = Decimal("200.00")
        d = PromoCodeDiscount("P", "CODE", "percent", 10, date(2024, 1, 1), True)
        self.assertIsNone(d.apply(ctx))


class TestRounding(unittest.TestCase):
    def test_half_to_even(self):
        self.assertEqual(round_money(Decimal("2.345")), Decimal("2.34"))
        self.assertEqual(round_money(Decimal("2.355")), Decimal("2.36"))


class TestEngine(unittest.TestCase):
    def test_three_for_two_then_percent(self):
        a = Product("1", "A", Decimal("100.00"), "X")
        order = make_order([CartItem(a, 3)], make_customer())
        configs = [
            {"type": "threeForTwo", "category": "X", "name": "3x2"},
            {"type": "percent", "value": 10, "name": "P"},
        ]
        engine = PricingEngine(configs)
        result = engine.calculate(order)
        self.assertEqual(result.base_total, Decimal("300.00"))
        self.assertEqual(len(result.applied_discounts), 2)
        self.assertEqual(result.applied_discounts[0].amount, Decimal("100.00"))
        self.assertEqual(result.applied_discounts[1].amount, Decimal("20.00"))
        self.assertEqual(result.final_total, Decimal("180.00"))

    def test_promo_beats_percent(self):
        a = Product("1", "A", Decimal("100.00"), "X")
        order = make_order([CartItem(a, 10)], make_customer(), promo="BIG")
        configs = [
            {"type": "percent", "value": 5, "name": "Small"},
            {"type": "promo", "code": "BIG", "kind": "percent", "value": 20,
             "name": "BigPromo", "active": True},
        ]
        engine = PricingEngine(configs)
        result = engine.calculate(order)
        names = [d.name for d in result.applied_discounts]
        self.assertIn("BigPromo", names)
        self.assertNotIn("Small", names)

    def test_tie_goes_to_promo(self):
        a = Product("1", "A", Decimal("100.00"), "X")
        order = make_order([CartItem(a, 10)], make_customer(), promo="SAME")
        configs = [
            {"type": "percent", "value": 10, "name": "Regular"},
            {"type": "promo", "code": "SAME", "kind": "percent", "value": 10,
             "name": "Promo", "active": True},
        ]
        engine = PricingEngine(configs)
        result = engine.calculate(order)
        names = [d.name for d in result.applied_discounts]
        self.assertIn("Promo", names)
        self.assertNotIn("Regular", names)

    def test_floor_zero(self):
        a = Product("1", "A", Decimal("100.00"), "X")
        order = make_order([CartItem(a, 1)], make_customer())
        configs = [{"type": "fixed", "value": 1000, "threshold": 0, "name": "Huge"}]
        engine = PricingEngine(configs)
        result = engine.calculate(order)
        self.assertEqual(result.final_total, Decimal("0.00"))

    def test_breakdown_order(self):
        a = Product("1", "A", Decimal("100.00"), "X")
        order = make_order([CartItem(a, 3)], make_customer(first=True))
        configs = [
            {"type": "threeForTwo", "category": "X", "name": "First"},
            {"type": "firstOrder", "name": "Second"},
        ]
        engine = PricingEngine(configs)
        result = engine.calculate(order)
        self.assertEqual(result.applied_discounts[0].name, "First")
        self.assertEqual(result.applied_discounts[1].name, "Second")


if __name__ == "__main__":
    unittest.main()