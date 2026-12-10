from decimal import Decimal, ROUND_HALF_EVEN
from abc import ABC, abstractmethod


def round_money(value):
    return value.quantize(Decimal("0.01"), rounding=ROUND_HALF_EVEN)


class Discount(ABC):
    def __init__(self, name):
        self.name = name

    @abstractmethod
    def apply(self, context):
        pass


class PercentDiscount(Discount):
    def __init__(self, name, percent):
        super().__init__(name)
        self.percent = Decimal(str(percent))

    def apply(self, context):
        if context.items_total <= Decimal("0"):
            return None
        amount = context.items_total * self.percent / Decimal("100")
        amount = round_money(amount)
        if amount > context.items_total:
            amount = context.items_total
        context.items_total = context.items_total - amount
        return (self.name, amount, "Скидка " + str(self.percent) + "% на товары")


class FixedDiscount(Discount):
    def __init__(self, name, value, threshold):
        super().__init__(name)
        self.value = Decimal(str(value))
        self.threshold = Decimal(str(threshold))

    def apply(self, context):
        if context.items_total < self.threshold:
            return None
        amount = self.value
        if amount > context.items_total:
            amount = context.items_total
        context.items_total = context.items_total - amount
        return (self.name, amount, "Фиксированная скидка от суммы " + str(self.threshold))


class ThreeForTwoDiscount(Discount):
    def __init__(self, name, category):
        super().__init__(name)
        self.category = category

    def apply(self, context):
        category_items = []
        for item in context.order.items:
            if item.product.category == self.category:
                category_items.append(item)
        total_quantity = 0
        for item in category_items:
            total_quantity = total_quantity + item.quantity
        free_count = total_quantity // 3
        if free_count == 0:
            return None
        prices = []
        for item in category_items:
            for i in range(item.quantity):
                prices.append(item.product.base_price)
        prices.sort()
        amount = Decimal("0")
        for i in range(free_count):
            amount = amount + prices[i]
        amount = round_money(amount)
        if amount > context.items_total:
            amount = context.items_total
        context.items_total = context.items_total - amount
        reason = "Категория " + self.category + ": " + str(total_quantity) + " единиц, " + str(free_count) + " бесплатно"
        return (self.name, amount, reason)


class LoyaltyDiscount(Discount):
    def __init__(self, name, percent, days):
        super().__init__(name)
        self.percent = Decimal(str(percent))
        self.days = days

    def apply(self, context):
        last = context.order.customer.last_purchase_date
        if last is None:
            return None
        if last > context.order.created_at:
            return None
        delta = context.order.created_at - last
        if delta.days > self.days:
            return None
        amount = context.items_total * self.percent / Decimal("100")
        amount = round_money(amount)
        if amount > context.items_total:
            amount = context.items_total
        context.items_total = context.items_total - amount
        reason = "Последняя покупка была " + str(delta.days) + " дней назад"
        return (self.name, amount, reason)


class FreeDeliveryDiscount(Discount):
    def __init__(self, name, threshold):
        super().__init__(name)
        self.threshold = Decimal(str(threshold))

    def apply(self, context):
        if context.items_total <= self.threshold:
            return None
        if context.delivery_cost <= Decimal("0"):
            return None
        amount = context.delivery_cost
        context.delivery_cost = Decimal("0")
        return (self.name, amount, "Бесплатная доставка от суммы " + str(self.threshold))


class FirstOrderDiscount(Discount):
    def __init__(self, name):
        super().__init__(name)
        self.percent = Decimal("10")

    def apply(self, context):
        if context.order.customer.is_first_order is False:
            return None
        amount = context.items_total * self.percent / Decimal("100")
        amount = round_money(amount)
        if amount > context.items_total:
            amount = context.items_total
        context.items_total = context.items_total - amount
        return (self.name, amount, "Первый заказ клиента")


class PromoCodeDiscount(Discount):
    def __init__(self, name, code, kind, value, end_date, active):
        super().__init__(name)
        self.code = code
        self.kind = kind
        self.value = Decimal(str(value))
        self.end_date = end_date
        self.active = active

    def apply(self, context):
        if self.active is False:
            return None
        if context.promo_code is None:
            return None
        if context.promo_code != self.code:
            return None
        if self.end_date is not None:
            if context.order.created_at > self.end_date:
                return None
        if context.promo_applied is True:
            return None
        if self.kind == "percent":
            amount = context.items_total * self.value / Decimal("100")
            amount = round_money(amount)
        else:
            amount = self.value
            amount = round_money(amount)
        if amount > context.items_total:
            amount = context.items_total
        context.items_total = context.items_total - amount
        context.promo_applied = True
        reason = "Промокод " + self.code
        return (self.name, amount, reason)