"""Локальный учебный каталог. Запуск: python app.py."""
from html import escape
from http.server import BaseHTTPRequestHandler, HTTPServer
import os
from urllib.parse import parse_qs, urlsplit

from orders import CATALOG, quote


def render_page(query: dict[str, list[str]]) -> str:
    item = query.get("item", ["notebook"])[0]
    quantity = query.get("quantity", ["1"])[0]
    options = "".join(
        f'<option value="{key}"{" selected" if key == item else ""}>{escape(name)}</option>'
        for key, (name, _) in CATALOG.items()
    )
    result = ""
    if "item" in query:
        try:
            order = quote(item, int(quantity))
            result = (
                f'<section id="result"><h2>Расчёт</h2><p>{escape(order.name)}, '
                f'{order.quantity} шт.</p><p>До скидки: {order.subtotal} ₽</p>'
                f'<p>Скидка: {order.discount} ₽</p>'
                f'<p id="total">Итого: {order.total} ₽</p></section>'
            )
        except (ValueError, TypeError):
            result = '<p role="alert">Проверьте введённые данные.</p>'
    return f"""<!doctype html>
<html lang="ru"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Учебный каталог</title>
<style>
* {{ box-sizing: border-box }}
body {{ margin: 0; background: #f2f5f7; color: #172e3b; font: 16px/1.5 Arial, sans-serif }}
main {{ max-width: 620px; margin: 32px auto; padding: 24px; background: white; border-radius: 12px }}
label {{ display: block; margin-top: 16px; font-weight: bold }}
select, input, button {{ font: inherit; padding: 10px; width: 100%; margin-top: 4px }}
button {{ margin-top: 20px; background: #176b71; color: white; border: 0; border-radius: 6px; cursor: pointer }}
section {{ margin-top: 24px; border-top: 1px solid #ccd7db }}
#total {{ font-weight: bold; font-size: 1.25rem }}
@media (max-width: 650px) {{ main {{ margin: 8px; padding: 16px }} }}
</style></head>
<body><main><h1>Учебный каталог</h1>
<p>Выберите товар и рассчитайте стоимость заказа.</p>
<form method="get" action="/">
<label for="item">Товар</label><select id="item" name="item">{options}</select>
<label for="quantity">Количество</label>
<input id="quantity" name="quantity" type="number" min="1" max="20" step="1" required value="{escape(quantity)}">
<button type="submit">Рассчитать</button></form>{result}
</main></body></html>"""


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        parsed = urlsplit(self.path)
        if parsed.path != "/":
            self.send_error(404)
            return
        data = render_page(parse_qs(parsed.query, keep_blank_values=True)).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)


if __name__ == "__main__":
    server = HTTPServer(("127.0.0.1", int(os.environ.get("PORT", "8000"))), Handler)
    print(f"Учебный каталог: http://127.0.0.1:{server.server_port}", flush=True)
    server.serve_forever()
