from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal
from typing import Optional, List


@dataclass
class Product:
    id: str
    name: str
    base_price: Decimal
    category: str


@dataclass
class CartItem:
    product: Product
    quantity: int


@dataclass
class Customer:
    id: str
    last_purchase_date: Optional[date]
    is_first_order: bool


@dataclass
class Order:
    id: str
    customer: Customer
    items: List[CartItem]
    promo_code: Optional[str]
    created_at: date
    delivery_cost: Decimal


@dataclass
class AppliedDiscount:
    name: str
    amount: Decimal
    reason: str


@dataclass
class PricingResult:
    base_total: Decimal
    applied_discounts: List[AppliedDiscount]
    final_total: Decimal


class DiscountContext:
    def __init__(self, order):
        self.order = order
        self.items_total = Decimal("0")
        self.delivery_cost = order.delivery_cost
        self.applied_discounts = []
        self.promo_code = order.promo_code
        self.promo_applied = False

    def add_discount(self, name, amount, reason):
        if amount <= Decimal("0"):
            return
        self.applied_discounts.append(AppliedDiscount(name, amount, reason))