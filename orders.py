"""Расчёт учебного заказа. Цены указаны в целых рублях."""
from dataclasses import dataclass

CATALOG = {
    "notebook": ("Блокнот", 120),
    "pen": ("Ручка", 250),
    "folder": ("Папка", 390),
}
MAX_QUANTITY = 20


@dataclass(frozen=True)
class Quote:
    name: str
    quantity: int
    unit_price: int
    subtotal: int
    discount: int
    total: int


def quote(item: str, quantity: int) -> Quote:
    """Рассчитать стоимость. Для 5 и более единиц действует скидка 10%."""
    if item not in CATALOG:
        raise ValueError("Неизвестный товар")
    if type(quantity) is not int or not 1 <= quantity <= MAX_QUANTITY:
        raise ValueError("Количество должно быть целым числом от 1 до 20")
    name, price = CATALOG[item]
    subtotal = price * quantity
    # Цены каталога кратны 10, поэтому скидка выражается целыми рублями.
    discount = subtotal // 10 if quantity >= 5 else 0
    return Quote(name, quantity, price, subtotal, discount, subtotal - discount)
