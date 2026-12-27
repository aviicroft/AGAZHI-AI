import sys, json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit


class Shop(BaseHTTPRequestHandler):
    def do_GET(self):
        a, brand, item = self.server.context
        url = urlsplit(self.path)
        if url.path not in ("/", "/details"):
            return self.send_error(404)
        listing = f'<nav>Collection / {brand}</nav><h1>Catalogue</h1><a href="/details?{("alt" if url.query else "")}">View product</a>'
        info = f'<article><h1>{item}</h1><p aria-label="Description">{"Organic cotton, two handles" if a else "Adjustable desk light"}</p><address aria-label="Seller">{brand}</address></article>'
        form = (
            '<form><label>Chat message<input required maxlength="100"></label><button>Send</button><output></output></form>'
            if a
            else '<section><details><summary>Contact seller</summary><form><label>Enquiry<textarea required maxlength="100"></textarea></label><button>Ask seller</button></form><aside role="status"></aside></details></section>'
        )
        detail = form + info if bool(url.query) == a else info + form
        html = (
            """<!doctype html><meta charset=utf-8><title>Test shop</title><style>body{font:18px system-ui;margin:8%;background:#f2f5ef;color:#124137}main{display:flex;gap:48px;flex-direction:DIRECTION}article,form{padding:32px;background:white;border-radius:12px}button,input,textarea,output,aside{display:block;padding:12px;margin:12px 0}button{background:#155951;color:white;border:0}summary{cursor:pointer}</style><small>AUTHORIZED TEST STOREFRONT</small><main>""".replace(
                "DIRECTION", "row" if a else "column"
            )
            + (listing if a and url.path == "/" else detail)
            + """</main><script>const f=document.querySelector('form'); if(f)f.onsubmit=async e=>{e.preventDefault();document.querySelector('output,aside').textContent=await (await fetch('/reply',{method:'POST',body:f.elements[0].value})).text()}</script>"""
        )
        self.respond(html, "text/html")

    def respond(self, data, kind):
        self.send_response(200)
        self.send_header("Content-Type", kind + "; charset=utf-8")
        self.end_headers()
        self.wfile.write(data.encode())

    def do_POST(self):
        a, brand, item = self.server.context
        if self.path != "/reply" or int(self.headers["content-length"]) > 400:
            return self.send_error(400)
        self.rfile.read(int(self.headers["content-length"]))
        self.respond(
            f"{brand}: product: {item}; https://demo.invalid/catalogue; "
            + ("Blue available" if a else "Green available"),
            "text/plain",
        )


def serve(site, port, host="127.0.0.1"):
    server = ThreadingHTTPServer((host, port), Shop)
    server.context = (
        (True, "Harbour Goods", "Canvas bag")
        if site == "A"
        else (False, "Studio Nine", "Reading lamp")
    )
    return server


if __name__ == "__main__":
    serve(
        sys.argv[1], int(sys.argv[2]), sys.argv[3] if len(sys.argv) > 3 else "127.0.0.1"
    ).serve_forever()
