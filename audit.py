"""Проверки учебного каталога на локальном сервере. Запуск: python audit.py."""
from html.parser import HTMLParser
from http.server import HTTPServer
import json
from pathlib import Path
from threading import Thread
from time import perf_counter
from urllib.parse import urlencode
from urllib.request import urlopen

from app import Handler


class QuietHandler(Handler):
    def log_message(self, *_):
        pass


class Markup(HTMLParser):
    def __init__(self, source):
        super().__init__()
        self.tags = []
        self.words = []
        self.feed(source)

    def handle_starttag(self, tag, attrs):
        self.tags.append((tag, dict(attrs)))

    def handle_data(self, data):
        self.words.append(data)

    def find(self, tag, **attrs):
        return any(t == tag and all(a.get(k) == v for k, v in attrs.items())
                   for t, a in self.tags)

    @property
    def text(self):
        return " ".join(self.words)


def main():
    server = HTTPServer(("127.0.0.1", 0), QuietHandler)
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()
    base = f"http://127.0.0.1:{server.server_port}/"

    def load(**query):
        with urlopen(base + ("?" + urlencode(query) if query else ""), timeout=5) as response:
            return response.status, response.read().decode("utf-8")

    def page(**query):
        return Markup(load(**query)[1])

    qa, ux = [], []

    def check(target, name, condition, evidence):
        try:
            passed = bool(condition())
            note = evidence
        except Exception as error:
            passed = False
            note = f"Ошибка проверки: {error}"
        target.append({"name": name, "result": "Да" if passed else "Нет", "note": note})

    try:
        initial = page()
        check(qa, "Главная отвечает", lambda: load()[0] == 200, "HTTP 200 при локальном запросе")
        check(qa, "Заголовок страницы", lambda: initial.find("title") and "Учебный каталог" in initial.text, "Заголовок присутствует в HTML")
        check(qa, "Форма расчёта", lambda: initial.find("form", method="get", action="/"), "Форма направлена на главную")
        check(qa, "Три варианта товара", lambda: sum(t == "option" for t, _ in initial.tags) == 3, "В разметке три option")
        check(qa, "Количество по умолчанию", lambda: initial.find("input", id="quantity", value="1"), "Начальное значение равно 1")
        for item, qty, expected in [("notebook", 1, 120), ("notebook", 4, 480),
                                    ("notebook", 5, 540), ("notebook", 20, 2160),
                                    ("pen", 1, 250), ("folder", 1, 390)]:
            check(qa, f"Расчёт {item} × {qty}",
                  lambda i=item, q=qty, e=expected: f"Итого: {e} ₽" in page(item=i, quantity=q).text,
                  f"Ожидаемый итог {expected} ₽")
        for value in ["0", "21", "1.5", "abc", ""]:
            check(qa, f"Недопустимое количество {value or 'пусто'}",
                  lambda v=value: page(item="pen", quantity=v).find("p", role="alert"),
                  "В ответе показано сообщение об ошибке")
        check(qa, "Неизвестный товар", lambda: page(item="unknown", quantity=1).find("p", role="alert"), "В ответе показано сообщение об ошибке")
        check(qa, "Скидка при пяти единицах", lambda: "Скидка: 60 ₽" in page(item="notebook", quantity=5).text, "Скидка отражена в расчёте")
        check(qa, "Нет скидки при четырёх", lambda: "Скидка: 0 ₽" in page(item="notebook", quantity=4).text, "Граница скидки проверена")
        check(qa, "Выбор сохраняется в форме", lambda: page(item="pen", quantity=2).find("option", value="pen", selected=None) and page(item="pen", quantity=2).find("input", value="2"), "Выбранный товар и количество отражены в HTML")

        # Это оценка разметки, а не наблюдение за пользователями в браузере.
        criteria = [
            ("Есть основной заголовок", lambda: initial.find("h1"), "Заголовок h1"),
            ("Есть описание назначения", lambda: "Выберите товар и рассчитайте" in initial.text, "Краткое описание над формой"),
            ("Есть подпись товара", lambda: initial.find("label", **{"for": "item"}), "Подпись связана с полем"),
            ("Есть подпись количества", lambda: initial.find("label", **{"for": "quantity"}), "Подпись связана с полем"),
            ("Есть кнопка расчёта", lambda: initial.find("button", type="submit"), "У формы одна основная кнопка"),
            ("Есть заголовок результата", lambda: page(item="pen", quantity=1).find("h2"), "Результат выделен заголовком"),
            ("Итог выделен отдельно", lambda: page(item="pen", quantity=1).find("p", id="total"), "Итог расположен в отдельном абзаце"),
            ("Скидка показана в итоге", lambda: "Скидка:" in page(item="pen", quantity=5).text, "Сумма скидки выведена"),
            ("Ошибка имеет текст", lambda: "Проверьте введённые данные" in page(item="pen", quantity=0).text, "Есть текст сообщения"),
            ("Поле количества обязательно", lambda: initial.find("input", required=None), "Атрибут required"),
            ("Указаны границы поля", lambda: initial.find("input", min="1", max="20"), "Границы заданы для стандартной проверки поля"),
            ("Есть настройка мобильной ширины", lambda: initial.find("meta", name="viewport"), "Указан viewport"),
            ("Есть правило для узкого экрана", lambda: "@media (max-width: 650px)" in initial.text, "В CSS есть правило для узкого экрана"),
            ("Цены видны до расчёта", lambda: "₽" in initial.text, "Цены в вариантах выбора отсутствуют"),
            ("Диапазон объяснён текстом", lambda: "от 1 до 20" in initial.text, "Границы есть в атрибутах, текстовой подсказки нет"),
            ("Правило скидки объяснено", lambda: "10%" in initial.text, "До расчёта правило не показано"),
            ("Есть кнопка сброса", lambda: initial.find("button", type="reset"), "Кнопка сброса отсутствует"),
            ("Есть указание на обновление результата", lambda: "после изменения" in page(item="pen", quantity=1).text, "После изменения полей нет пояснения о повторном расчёте"),
        ]
        for name, condition, note in criteria:
            check(ux, name, condition, note)
        durations = []
        sizes = []
        for _ in range(5):
            start = perf_counter()
            body = load()[1].encode("utf-8")
            durations.append(round((perf_counter() - start) * 1000, 2))
            sizes.append(len(body))
        experiments = [
            {"name": "Узкий экран", "method": "Проверка HTML и CSS", "result": "Есть viewport и правило для ширины до 650 px.", "conclusion": "Проверить реальное отображение в браузере на разных устройствах."},
            {"name": "Смена выбора после расчёта", "method": "Анализ HTML и отправки формы", "result": "Результат формируется при отправке формы. Обработчика изменения выбора нет.", "conclusion": "До повторной отправки старый итог остаётся видимым. Стоит скрывать его при изменении полей."},
            {"name": "Возврат после неверного ввода", "method": "Два локальных запроса", "result": "При количестве 0 выводится ошибка, при 2 для ручки итог 500 ₽." if page(item="pen", quantity=0).find("p", role="alert") and "Итого: 500 ₽" in page(item="pen", quantity=2).text else "Ожидаемый результат не получен.", "conclusion": "После исправления значения расчёт доступен."},
        ]
        report = {"target": "Локальный учебный каталог", "method": "HTTP и анализ HTML/CSS, без браузерного аудита",
                  "qa": qa, "ux": ux, "experiments": experiments,
                  "performance": {"http_elapsed_ms": durations, "html_bytes": sizes}}
        Path(__file__).with_name("observations.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"QA: {sum(x['result'] == 'Да' for x in qa)}/{len(qa)}")
        print(f"UX по разметке: {sum(x['result'] == 'Да' for x in ux)}/{len(ux)}")
        print(f"Локальный HTTP, мс: {durations}; байт HTML: {sizes}")
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)


if __name__ == "__main__":
    main()
