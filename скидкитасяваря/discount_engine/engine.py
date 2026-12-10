from decimal import Decimal
from discounts import round_money
from factory import DiscountFactory
from models import DiscountContext, PricingResult


class PricingEngine:
    def __init__(self, configs):
        self.configs = configs

    def calculate(self, order):
        context = DiscountContext(order)

        items_total = Decimal("0")
        for item in order.items:
            items_total = items_total + item.product.base_price * item.quantity
        context.items_total = items_total

        base_total = items_total + order.delivery_cost

        strategies = []
        for config in self.configs:
            strategies.append(DiscountFactory.create(config))

        three_for_two = []
        percents = []
        fixed = []
        delivery = []
        loyalty = []
        first_order = []
        promo_percent = []
        promo_fixed = []

        for strategy in strategies:
            cls_name = strategy.__class__.__name__
            if cls_name == "ThreeForTwoDiscount":
                three_for_two.append(strategy)
            elif cls_name == "PercentDiscount":
                percents.append(strategy)
            elif cls_name == "FixedDiscount":
                fixed.append(strategy)
            elif cls_name == "FreeDeliveryDiscount":
                delivery.append(strategy)
            elif cls_name == "LoyaltyDiscount":
                loyalty.append(strategy)
            elif cls_name == "FirstOrderDiscount":
                first_order.append(strategy)
            elif cls_name == "PromoCodeDiscount":
                if strategy.kind == "percent":
                    promo_percent.append(strategy)
                else:
                    promo_fixed.append(strategy)

        for strategy in three_for_two:
            result = strategy.apply(context)
            if result is not None:
                context.add_discount(result[0], result[1], result[2])

        for strategy in loyalty:
            result = strategy.apply(context)
            if result is not None:
                context.add_discount(result[0], result[1], result[2])

        for strategy in first_order:
            result = strategy.apply(context)
            if result is not None:
                context.add_discount(result[0], result[1], result[2])

                chosen_promo = None
        if len(promo_percent) > 0:
            before = context.items_total
            best_promo_amount = Decimal("-1")
            for promo in promo_percent:
                if promo.active is False:
                    continue
                if context.promo_code is None:
                    continue
                if context.promo_code != promo.code:
                    continue
                if promo.end_date is not None:
                    if order.created_at > promo.end_date:
                        continue
                amount = before * promo.value / Decimal("100")
                amount = round_money(amount)
                if amount > before:
                    amount = before
                if amount > best_promo_amount:
                    best_promo_amount = amount
                    chosen_promo = promo

            best_percent_amount = Decimal("-1")
            best_percent_strategy = None
            for strategy in percents:
                amount = before * strategy.percent / Decimal("100")
                amount = round_money(amount)
                if amount > before:
                    amount = before
                if amount > best_percent_amount:
                    best_percent_amount = amount
                    best_percent_strategy = strategy

            if chosen_promo is not None and best_promo_amount >= best_percent_amount:
                result = chosen_promo.apply(context)
                if result is not None:
                    context.add_discount(result[0], result[1], result[2])
            elif best_percent_strategy is not None:
                result = best_percent_strategy.apply(context)
                if result is not None:
                    context.add_discount(result[0], result[1], result[2])
        else:
            for strategy in percents:
                result = strategy.apply(context)
                if result is not None:
                    context.add_discount(result[0], result[1], result[2])

        for strategy in fixed:
            result = strategy.apply(context)
            if result is not None:
                context.add_discount(result[0], result[1], result[2])

        for strategy in promo_fixed:
            if strategy.active is False:
                continue
            if context.promo_code is None:
                continue
            if context.promo_code != strategy.code:
                continue
            if strategy.end_date is not None:
                if order.created_at > strategy.end_date:
                    continue
            result = strategy.apply(context)
            if result is not None:
                context.add_discount(result[0], result[1], result[2])

        for strategy in delivery:
            result = strategy.apply(context)
            if result is not None:
                context.add_discount(result[0], result[1], result[2])

        final_total = context.items_total + context.delivery_cost
        final_total = round_money(final_total)

        return PricingResult(base_total, context.applied_discounts, final_total)