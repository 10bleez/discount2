from datetime import date
from decimal import Decimal
from config_provider import ConfigProvider
from engine import PricingEngine
from models import Product, CartItem, Customer, Order


def main():
    book1 = Product("1", "Книга A", Decimal("500.00"), "Книги")
    book2 = Product("2", "Книга B", Decimal("300.00"), "Книги")
    book3 = Product("3", "Книга C", Decimal("200.00"), "Книги")
    pen = Product("4", "Ручка", Decimal("100.00"), "Канцелярия")

    items = [
        CartItem(book1, 2),
        CartItem(book2, 1),
        CartItem(book3, 2),
        CartItem(pen, 3),
    ]

    customer = Customer("c1", date(2024, 1, 1), True)
    order = Order("o1", customer, items, "SALE10", date(2024, 1, 20), Decimal("300.00"))

    configs = [
        {"type": "threeForTwo", "category": "Книги", "name": "3 по цене 2"},
        {"type": "percent", "value": 10, "name": "Осенняя распродажа"},
        {"type": "fixed", "value": 500, "threshold": 3000, "name": "500 рублей от 3000"},
        {"type": "loyalty", "percent": 5, "days": 30, "name": "Лояльность"},
        {"type": "firstOrder", "name": "Первый заказ"},
        {"type": "promo", "code": "SALE10", "kind": "percent", "value": 10,
         "name": "Промокод SALE10", "end_date": date(2024, 2, 1), "active": True},
        {"type": "freeDelivery", "threshold": 5000, "name": "Бесплатная доставка"},
    ]

    provider = ConfigProvider()
    provider.set_configs(configs)

    engine = PricingEngine(provider.get_configs())
    result = engine.calculate(order)

    print("baseTotal:", result.base_total)
    print("appliedDiscounts:")
    for d in result.applied_discounts:
        print("  ", d.name, d.amount, d.reason)
    print("finalTotal:", result.final_total)


if __name__ == "__main__":
    main()