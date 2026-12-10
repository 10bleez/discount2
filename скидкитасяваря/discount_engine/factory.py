from discounts import (
    PercentDiscount,
    FixedDiscount,
    ThreeForTwoDiscount,
    LoyaltyDiscount,
    FreeDeliveryDiscount,
    FirstOrderDiscount,
    PromoCodeDiscount,
)


class DiscountFactory:
    @staticmethod
    def create(config):
        kind = config.get("type")
        name = config.get("name", "Скидка")
        if kind == "percent":
            return PercentDiscount(name, config.get("value"))
        if kind == "fixed":
            return FixedDiscount(name, config.get("value"), config.get("threshold"))
        if kind == "threeForTwo":
            return ThreeForTwoDiscount(name, config.get("category"))
        if kind == "loyalty":
            return LoyaltyDiscount(name, config.get("percent"), config.get("days"))
        if kind == "freeDelivery":
            return FreeDeliveryDiscount(name, config.get("threshold"))
        if kind == "firstOrder":
            return FirstOrderDiscount(name)
        if kind == "promo":
            return PromoCodeDiscount(
                name,
                config.get("code"),
                config.get("kind"),
                config.get("value"),
                config.get("end_date"),
                config.get("active", True),
            )
        raise ValueError("Неизвестный тип скидки: " + str(kind))