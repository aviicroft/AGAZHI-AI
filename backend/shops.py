import os, re
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright


def visit(platform, alternate, question, submit):
    origins = {"Shop A": "http://127.0.0.1:8101", "Shop B": "http://127.0.0.1:8102"}
    if os.getenv("SHOP_NETWORK") == "compose":
        origins = {"Shop A": "http://shop-a:8101", "Shop B": "http://shop-b:8102"}
    origin = origins[platform]
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="msedge" if os.name == "nt" else None)
        ctx = browser.new_context(accept_downloads=False, service_workers="block")

        def fence(route):
            r = route.request
            u = urlsplit(r.url)
            if u.scheme + "://" + u.netloc == origin and (r.method, u.path) in [
                ("GET", "/"),
                ("GET", "/details"),
                ("POST", "/reply"),
            ]:
                response = route.fetch(max_redirects=0)
                if response.status == 200:
                    route.fulfill(response=response)
                else:
                    route.abort()
            else:
                route.abort()

        ctx.route("**/*", fence)
        page = ctx.new_page()
        page.set_default_timeout(4000)
        page.goto(origin + ("/?alt" if alternate else "/"))

        def check():
            if (
                not page.url.startswith(origin + "/")
                or page.locator("input[type=password],iframe").count()
                or page.get_by_text(re.compile("captcha|sign in|login", re.I)).count()
            ):
                raise ValueError("Challenge or unsupported authentication")

        check()
        link = page.get_by_role("link", name=re.compile("product", re.I))
        if link.count():
            if link.get_attribute("href") not in (
                "/details",
                "/details?",
                "/details?alt",
            ):
                raise ValueError("Unapproved product destination")
            link.click()
            check()
        info = dict(
            url=page.url,
            product=page.get_by_role("heading").inner_text(),
            seller=page.get_by_label("Seller").inner_text(),
            description=page.get_by_label("Description").inner_text(),
        )
        toggle = page.get_by_text("Contact seller")
        if toggle.count():
            toggle.click()
            check()
        page.get_by_role("textbox", name=re.compile("message|enquiry", re.I)).fill(
            question
        )

        def exchange():
            page.get_by_role("button", name=re.compile("send|ask", re.I)).click()
            out = page.get_by_role("status")
            out.wait_for(state="visible")
            from playwright.sync_api import expect

            expect(out).to_have_text(re.compile(".+"))
            return info, out.inner_text()

        return submit(exchange)
