"""Run against the single-origin loopback release using local Chrome."""

from pathlib import Path

from playwright.sync_api import expect, sync_playwright

root = Path(__file__).resolve().parents[1]
base = "http://127.0.0.1:8000/"


def verify():
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome")
        page = browser.new_page()
        health = page.request.get(base + "api/v1/health")
        assert health.json()["environment"] == "production"
        assert "content-security-policy" in health.headers
        assert page.request.get(base + "api/docs").status == 404
        assert (
            page.request.post(
                base + "api/v1/simulator",
                headers={"Origin": "https://example.org"},
                data={},
            ).status
            == 403
        )
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on(
            "console",
            lambda e: errors.append(e.text[:250]) if e.type == "error" else None,
        )
        expect.set_options(timeout=45000)
        page.set_default_timeout(45000)
        checks = {
            "overview": "[data-metric=gmv]",
            "sales": ".results tbody",
            "customers": ".heatmaplayer image",
            "products": ".results tbody",
            "sellers": ".results tbody",
            "delivery": ".results tbody",
            "geography": ".map-list button",
            "reviews": ".results tbody",
            "diagnosis": ".bridge button",
            "forecasting": ".forecast-chart",
            "anomalies": ".results tbody",
            "insights": ".priority",
            "simulator": "fieldset tbody",
            "pipeline": ".results tbody",
            "quality": ".results tbody",
            "reports": ".report-choice",
            "replay": ".control-form",
            "setup": "h1",
            "dictionary": "h1",
            "settings": "h1",
        }
        for route, selector in checks.items():
            page.set_viewport_size({"width": 1440, "height": 1030})
            page.goto(base + route)
            page.wait_for_selector(selector + ",[role=alert]", state="visible")
            assert not page.locator("[role=alert]").count(), (
                route,
                page.locator("[role=alert]").first.inner_text(),
            )
            print(route, flush=True)
            if route == "overview":
                expect(page.locator("[data-metric=gmv]")).to_have_attribute(
                    "title", "R$5,454,903.48"
                )
                page.wait_for_selector(".map-list button")
            if route in {
                "overview",
                "forecasting",
                "diagnosis",
                "reports",
                "simulator",
            }:
                page.wait_for_timeout(350)
                page.screenshot(path=str(root / "reports" / (route + ".png")))
            if route == "simulator":
                page.get_by_text("Pin calculated scenario").click()
                page.get_by_role("spinbutton").first.fill("10")
                page.get_by_text("Calculate", exact=True).click()
                expect(page.locator("fieldset")).to_be_enabled()
                expect(page.locator("fieldset")).to_contain_text("Order growth 10%")
                expect(page.locator("fieldset")).to_contain_text("Pinned")
            if route == "forecasting":
                page.get_by_role("combobox").last.select_option("30")
                expect(page.locator(".dashboard")).to_contain_text("30 days")
            if route == "reports":
                with page.expect_download() as download:
                    page.get_by_text("Download PDF").click()
                assert download.value.path().read_bytes().startswith(b"%PDF")
            for width in (1024, 390, 320):
                page.set_viewport_size({"width": width, "height": 840})
                page.wait_for_timeout(175)
                if page.evaluate("document.documentElement.scrollWidth>innerWidth"):
                    errors.append(
                        (
                            route,
                            width,
                            page.evaluate("document.documentElement.scrollWidth"),
                        )
                    )
            if errors:
                print(errors[-1], flush=True)
        browser.close()
        assert not errors, errors


if __name__ == "__main__":
    verify()
