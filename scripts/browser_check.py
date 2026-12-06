"""Real Chromium checks and final-application exports for the single-model interface."""

from pathlib import Path
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import threading
import json
import os
import calendar
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


server = ThreadingHTTPServer(
    ("127.0.0.1", 0), partial(QuietHandler, directory=str(ROOT / "dist"))
)
threading.Thread(target=server.serve_forever, daemon=True).start()
checks = []


def check(name, passed, detail=""):
    checks.append({"check": name, "passed": bool(passed), "detail": detail})
    assert passed, (name, detail)


def run():
    data = json.loads((ROOT / "data/processed/dashboard.json").read_text())
    records = data["records"]
    by_id = {r["id"]: r for r in records}
    with sync_playwright() as pw:
        browser = pw.chromium.launch(
            executable_path=os.getenv("CHROME_EXECUTABLE") or None,
            headless=True,
            args=["--no-sandbox"],
        )
        page = browser.new_page(
            viewport={"width": 1500, "height": 1120},
            device_scale_factor=2,
            reduced_motion="reduce",
        )
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        url = f"http://127.0.0.1:{server.server_port}"
        page.goto(url, wait_until="networkidle")
        page.wait_for_function('typeof houseLensSnapshot==="function"')
        snap = lambda: page.evaluate("houseLensSnapshot()")

        def export(id, name):
            node = page.locator("#" + id)
            node.screenshot(path=str(ROOT / "report/figures" / f"{name}.png"))
            source = node.evaluate(
                """original=>{
     const svg=original.cloneNode(true),vb=svg.getAttribute('viewBox').split(' ').map(Number);
     svg.setAttribute('xmlns','http://www.w3.org/2000/svg');svg.setAttribute('width',vb[2]);svg.setAttribute('height',vb[3]);
     const a=[original,...original.querySelectorAll('*')],b=[svg,...svg.querySelectorAll('*')];
     a.forEach((n,i)=>{const s=getComputedStyle(n);for(const p of ['fill','stroke','stroke-width','stroke-dasharray','font-family','font-size','font-weight','opacity','display']){let v=s.getPropertyValue(p);if(v){b[i].style.setProperty(p,v);b[i].setAttribute(p,v.replace('px',''));}}});
     return svg.outerHTML;
   }"""
            )
            (ROOT / "report/figures" / f"{name}.svg").write_text(source)

        def check_yearly(label):
            state = snap()
            selected = [by_id[i] for i in state["rows"]]
            expected = []
            for year in range(2006, 2011):
                prices = [r["SalePrice"] for r in selected if r["YearSold"] == year]
                expected.append(
                    {
                        "year": year,
                        "n": len(prices),
                        "mean": sum(prices) / len(prices) if prices else None,
                    }
                )
            actual = state["yearly"]
            correct = all(
                a["year"] == e["year"]
                and a["n"] == e["n"]
                and (
                    a["mean"] is None
                    if e["mean"] is None
                    else abs(a["mean"] - e["mean"]) < 1e-7
                )
                for a, e in zip(actual, expected)
            )
            check(
                "annual means/counts: " + label,
                len(actual) == 5
                and correct
                and page.locator(".yearly-point").count()
                == sum(e["n"] > 0 for e in expected),
            )

        def check_peers(label):
            state = snap()
            house = by_id[state["state"]["houseId"]]
            scope = (
                records
                if state["state"]["comparisonScope"] == "all"
                else [by_id[i] for i in state["rows"]]
            )
            expected = [
                r
                for r in scope
                if r["id"] != house["id"]
                and abs(r["SalePrice"] - house["SalePrice"])
                <= house["SalePrice"] * state["state"]["priceTolerance"] + 1e-8
            ]
            expected.sort(
                key=lambda r: (
                    abs(r["SalePrice"] - house["SalePrice"]),
                    abs(r["GrLivArea"] - house["GrLivArea"]),
                    int(r["id"]),
                )
            )
            check(
                "price neighbours: " + label,
                state["peers"] == [r["id"] for r in expected[:6]]
                and page.locator("#comparable-body tr").count()
                == min(6, len(expected)) + 1,
            )

        def select(id):
            page.locator(f'.scatter-point[data-id="{id}"]').focus()
            page.keyboard.press("Enter")

        check(
            "real data and split load",
            snap()["stats"]["n"] == 2930 and data["models"]["ridge"]["test"]["n"] == 586,
        )
        check(
            "one fixed Ridge model in interface",
            page.locator("#model").count() == 0 and set(data["models"]) == {"ridge"},
        )
        check(
            "comparison section removed",
            page.locator("#comparison").count() == 0
            and "MODEL COMPARISON" not in page.locator("body").inner_text(),
        )
        check(
            "point counts equal denominators",
            page.locator(".scatter-point").count() == 2930,
        )
        check("no load exceptions", not errors, str(errors))
        check_yearly("all records")
        check(
            "new version visible",
            snap()["version"] == "3.0"
            and page.locator("body").get_attribute("data-app-version") == "3.0",
        )
        check(
            "model panels deleted, not hidden",
            page.locator(
                "#prediction,#residual,#coefficients,#comparison,#residual-feature"
            ).count()
            == 0,
        )
        source = (ROOT / "dist/js/charts.js").read_text() + (
            ROOT / "dist/js/app.js"
        ).read_text()
        check(
            "old chart render functions removed",
            all(
                name not in source
                for name in [
                    "renderPrediction",
                    "renderResidual",
                    "renderComparison",
                    "renderCoefficients",
                ]
            ),
        )
        check(
            "no house-photo feature added",
            page.locator("#main input[type=file],#main img").count() == 0,
        )
        page.screenshot(path=str(ROOT / "report/figures/dashboard.png"))
        for chart, name in [
            ("scatter", "area_price"),
            ("neighborhood", "neighborhoods"),
            ("yearly-price", "yearly_prices"),
            ("feature-distribution", "price_distribution"),
        ]:
            export(chart, name)
        select(records[0]["id"])
        house = records[0]
        check(
            "selection opens property profile",
            page.locator("#house-content").is_visible()
            and snap()["state"]["houseId"] == house["id"],
        )
        check(
            "single estimate optional and no model table",
            not page.locator("#optional-estimate").evaluate("(n)=>n.open")
            and page.locator("#house-body").count() == 0,
        )
        check(
            "all 82 source attributes available",
            page.locator("#house-attributes-body tr").count() == 82,
        )
        check(
            "profile age and neighbourhood source values",
            f"{house['AgeAtSale']} years" in page.locator("#house-facts").inner_text()
            and house["Neighborhood"] in page.locator("#house-title").inner_text(),
        )
        sale = house["property"]["sale_history"][0]
        check(
            "recorded sale date is real",
            calendar.month_name[sale["month"]]
            in page.locator("#sale-history").inner_text()
            and str(sale["year"]) in page.locator("#sale-history").inner_text(),
        )
        check(
            "incomplete purchase history disclosed",
            "Only one sale per property" in page.locator("#house-content").inner_text(),
        )
        check(
            "profile shows recorded sale label",
            page.locator("#house-split").inner_text() == "RECORDED SALE",
        )
        check_peers("default 10 percent")

        def check_amenities(label):
            selected = [
                by_id[snap()["state"]["houseId"]],
                *[by_id[i] for i in snap()["peers"]],
            ]

            def expected(f, key):
                if key == "air":
                    return (
                        True
                        if f.get("Central Air") == "Y"
                        else False if f.get("Central Air") == "N" else None
                    )
                if key == "garage":
                    values = [f.get("Garage Cars"), f.get("Garage Area")]
                    return (
                        True
                        if any(v is not None and v > 0 for v in values)
                        else False if any(v == 0 for v in values) else None
                    )
                if key == "porch":
                    values = [
                        f.get(k)
                        for k in [
                            "Open Porch SF",
                            "Enclosed Porch",
                            "3Ssn Porch",
                            "Screen Porch",
                        ]
                    ]
                    return (
                        True
                        if any(v is not None and v > 0 for v in values)
                        else False if all(v is not None for v in values) else None
                    )
                v = f.get(
                    {
                        "basement": "Total Bsmt SF",
                        "fireplace": "Fireplaces",
                        "deck": "Wood Deck SF",
                        "pool": "Pool Area",
                    }[key]
                )
                return None if v is None else v > 0

            rows = snap()["amenities"]
            correct = len(rows) == 7 and all(
                [c["houseId"] for c in row["cells"]] == [h["id"] for h in selected]
                and all(
                    c["available"] == expected(h["property"]["facts"], row["key"])
                    for c, h in zip(row["cells"], selected)
                )
                for row in rows
            )
            check(
                "source amenity matrix: " + label,
                correct and page.locator(".amenity-cell").count() == 7 * len(selected),
            )
            check(
                "amenity table matches matrix: " + label,
                page.locator("#amenity-table-body tr").count() == 7
                and page.locator("#amenity-table-head th").count() == len(selected) + 1,
            )

        check_amenities("initial selected house")
        export("amenities", "amenity_comparison")
        initial = snap()["peers"]
        page.locator("#optional-estimate summary").click()
        check(
            "scenario form has all 18 inputs",
            page.locator("#estimate-inputs input,#estimate-inputs select").count() == 18,
        )
        page.click("#estimate-form button[type=submit]")
        number = lambda text: float(text.replace("$", "").replace(",", ""))
        check(
            "scenario reproduces saved Ridge estimate",
            abs(
                number(page.locator("#estimate-value").inner_text())
                - house["predictions"]["ridge"]["usd"]
            )
            <= 0.50001,
        )
        index = data["linear_specs"]["ridge"]["numeric"].index("GrLivArea")
        beta = (
            data["linear_specs"]["ridge"]["coefficients"][index]
            / data["linear_specs"]["ridge"]["scales"][index]
        )
        import math

        page.fill("#estimate-inputs [name=GrLivArea]", str(house["GrLivArea"] + 100))
        page.click("#estimate-form button[type=submit]")
        check(
            "edited scenario uses single Ridge formula",
            abs(
                number(page.locator("#estimate-value").inner_text())
                - house["predictions"]["ridge"]["usd"] * math.exp(beta * 100)
            )
            <= 0.50001
            and snap()["peers"] == initial,
        )
        scenario_value = page.locator("#estimate-value").inner_text()
        page.select_option("#price-window", "0.05")
        check(
            "comparison changes preserve edited scenario inputs",
            float(page.locator('#estimate-inputs [name="GrLivArea"]').input_value())
            == house["GrLivArea"] + 100
            and page.locator("#estimate-value").inner_text() == scenario_value,
        )
        page.select_option("#price-window", "0.1")
        page.click("#reset-estimate")
        check(
            "scenario reset restores source inputs",
            float(page.locator("#estimate-inputs [name=GrLivArea]").input_value())
            == house["GrLivArea"],
        )
        page.locator("#optional-estimate summary").click()
        page.locator("#house-panel").screenshot(
            path=str(ROOT / "report/figures/property_profile.png")
        )
        for tolerance in ["0", "0.05", "0.2"]:
            page.select_option("#price-window", tolerance)
            check_peers("window " + tolerance)
            check_amenities("window " + tolerance)
        page.select_option("#price-window", "0.1")
        peer = snap()["peers"][0]
        page.locator(".open-house").first.focus()
        page.keyboard.press("Enter")
        check(
            "peer button opens its profile",
            snap()["state"]["houseId"] == peer
            and f"House {peer}" in page.locator("#house-title").inner_text(),
        )
        check_peers("after opening a peer")
        check_amenities("opened peer")
        other = next(
            r["Neighborhood"]
            for r in records
            if r["Neighborhood"] != by_id[peer]["Neighborhood"]
        )
        page.select_option("#neighborhoods", [other])
        check(
            "outside-filter profile remains explicit",
            "outside the current dashboard filters"
            in page.locator("#house-filter-note").inner_text(),
        )
        check_peers("all-source candidates independent of filters")
        page.select_option("#comparison-scope", "filtered")
        check_peers("filtered candidate scope")
        check_amenities("filtered candidates")
        page.click("#reset")
        unique = next(
            r
            for r in records
            if sum(s["SalePrice"] == r["SalePrice"] for s in records) == 1
        )
        select(unique["id"])
        page.select_option("#price-window", "0")
        check_peers("unique exact price")
        check_amenities("no peers")
        check(
            "no peers gives clear empty state",
            page.locator("#comparable-empty").is_visible(),
        )
        page.click("#reset")
        page.locator("#neighborhoods").focus()
        page.keyboard.press("ArrowDown")
        check(
            "native filter keyboard operation",
            snap()["state"]["neighborhoods"] != ["all"],
        )
        page.click("#reset")
        page.select_option("#neighborhoods", ["NAmes"])
        check(
            "single neighbourhood count",
            snap()["stats"]["n"] == sum(r["Neighborhood"] == "NAmes" for r in records),
        )
        check_yearly("neighbourhood")
        page.select_option("#neighborhoods", ["NAmes", "CollgCr"])
        check(
            "multiple neighbourhood count",
            snap()["stats"]["n"]
            == sum(r["Neighborhood"] in ["NAmes", "CollgCr"] for r in records),
        )
        check_yearly("multi-select")
        page.click("#reset")
        page.select_option("#bedrooms", "3")
        check(
            "bedroom filter",
            snap()["stats"]["n"] == sum(r["BedroomAbvGr"] == 3 for r in records),
        )
        check_yearly("bedrooms")
        page.click("#reset")
        page.fill("#price-max", "200000")
        page.locator("#price-max").dispatch_event("change")
        check(
            "price filter",
            snap()["stats"]["n"] == sum(r["SalePrice"] <= 200000 for r in records),
        )
        check_yearly("observed price")
        page.click("#reset")
        page.fill("#quality-min", "8")
        page.locator("#quality-min").dispatch_event("change")
        check(
            "quality filter",
            snap()["stats"]["n"] == sum(r["OverallQual"] >= 8 for r in records),
        )
        check_yearly("quality")
        page.click("#reset")
        before = snap()["stats"]["median"]
        page.check("#log-price")
        check(
            "log axis preserves observed prices",
            snap()["stats"]["median"] == before
            and "Natural log" in page.locator("#scatter .y-label").text_content(),
        )
        page.uncheck("#log-price")
        page.locator(".scatter-point").first.focus()
        page.keyboard.press("Enter")
        first = snap()["state"]["houseId"]
        page.locator(".scatter-point").first.focus()
        page.keyboard.press("ArrowRight")
        page.keyboard.press("Space")
        check("scatter arrow and Space selection", snap()["state"]["houseId"] != first)
        page.click("#reset")
        page.locator("#scatter").scroll_into_view_if_needed()
        points = page.locator("#scatter").evaluate(
            """s=>{const m=s.getScreenCTM(),x=s.__areaScale;return {x1:m.a*x(1000)+m.e,x2:m.a*x(2000)+m.e,y:m.d*(370-47)+m.f};}"""
        )
        page.mouse.move(points["x1"], points["y"])
        page.mouse.down()
        page.mouse.move(points["x2"], points["y"], steps=10)
        page.mouse.up()
        a = snap()["state"]["area"]
        check(
            "actual mouse brush updates cohort",
            a is not None
            and snap()["stats"]["n"]
            == sum(a[0] <= r["GrLivArea"] <= a[1] for r in records),
        )
        check_yearly("area brush")
        page.click("#clear-brush")
        check("clear brush restores all records", snap()["stats"]["n"] == 2930)
        page.fill("#price-min", "300000")
        page.locator("#price-min").dispatch_event("change")
        page.fill("#price-max", "100000")
        page.locator("#price-max").dispatch_event("change")
        check(
            "invalid range clears points and warns",
            snap()["stats"]["n"] == 0
            and page.locator("#status").get_attribute("class") == "error"
            and page.locator(".scatter-point").count() == 0,
        )
        check_yearly("invalid range")
        page.click("#reset")
        page.select_option("#neighborhoods", [])
        check(
            "empty neighbourhood selection clears metrics",
            snap()["stats"]["n"] == 0
            and page.locator("#metric-median").inner_text() == "N/A",
        )
        check_yearly("empty selection")
        page.click("#reset")
        page.fill("#quality-min", "")
        page.locator("#quality-min").dispatch_event("change")
        check(
            "blank quality warns",
            snap()["stats"]["n"] == 0
            and page.locator("#status").get_attribute("class") == "error",
        )
        groups = {}
        for r in records:
            groups.setdefault(r["Neighborhood"], set()).add(r["YearSold"])
        gap = next(
            name
            for name, years in groups.items()
            if len(years) > 1
            and any(year not in years for year in range(min(years), max(years) + 1))
        )
        page.click("#reset")
        page.select_option("#neighborhoods", [gap])
        check_yearly("missing intermediate years")
        check(
            "annual line breaks across gaps",
            page.locator(".yearly-line").get_attribute("d").count("M") >= 2,
        )
        page.click("#reset")
        page.locator(".neighborhood-bar").first.focus()
        page.keyboard.press("Enter")
        check(
            "neighbourhood bar keyboard filters",
            snap()["state"]["neighborhoods"] != ["all"],
        )
        page.click("#reset")
        yearly = snap()["yearly"]
        cells = page.locator("#yearly-body tr").evaluate_all(
            "(ns)=>ns.map(n=>[...n.children].map(c=>c.textContent))"
        )
        check(
            "annual table equals plotted means",
            len(cells) == 5
            and all(
                int(c[0]) == v["year"]
                and int(c[2].replace(",", "")) == v["n"]
                and abs(float(c[1].replace("$", "").replace(",", "")) - v["mean"])
                <= 0.500001
                for c, v in zip(cells, yearly)
            ),
        )
        page.locator(".yearly-point").first.focus()
        page.keyboard.press("Enter")
        check(
            "annual keyboard tooltip",
            page.locator(".tooltip").count() == 1
            and "Mean observed price" in page.locator(".tooltip").inner_text(),
        )
        check(
            "scatter alternative table denominator",
            page.locator("#scatter-body tr").count() == 2930,
        )
        check(
            "reduced motion supported",
            page.evaluate('matchMedia("(prefers-reduced-motion: reduce)").matches'),
        )
        select(records[0]["id"])
        for width, height, name in [(768, 1024, "tablet"), (390, 844, "mobile")]:
            page.set_viewport_size({"width": width, "height": height})
            page.screenshot(path=str(ROOT / "report/figures" / f"{name}.png"))
            check(
                f"{width}px page width contains profile/table overflow",
                page.evaluate("document.documentElement.scrollWidth<=innerWidth"),
            )
        check(
            "About links replace Methodology navigation",
            page.locator('a[href="about.html"]').count() == 2
            and page.locator('a[href="methodology.html"]').count() == 0,
        )
        page.locator('a[href="about.html"]').first.click()
        page.wait_for_url("**/about.html")
        check(
            "About route and title",
            page.locator("h1").inner_text() == "About this project",
        )
        expected_guides = {
            "filters",
            "summary-cards",
            "scatter",
            "feature-distribution",
            "house-panel",
            "comparable-body",
            "amenities",
            "optional-estimate",
            "neighborhood",
            "yearly-price",
            "tables-and-status",
        }
        guide_targets = lambda tab: set(
            tab.locator("[data-guide-for]").evaluate_all(
                "nodes => nodes.map(node => node.dataset.guideFor)"
            )
        )
        check(
            "About explains all eleven feature groups",
            guide_targets(page) == expected_guides,
        )
        check(
            "About introduction, role and source coverage",
            page.locator("#project-purpose").count() == 1
            and "2,930" in page.locator("#project-data").inner_text()
            and "82" in page.locator("#project-data").inner_text()
            and "AmesHousing 0.0.4" in page.locator("#project-data").inner_text(),
        )
        check(
            "About contents anchors resolve",
            page.locator(".about-toc a").evaluate_all(
                "nodes => nodes.every(node =>"
                " document.querySelector(node.getAttribute('href')))"
            ),
        )
        check(
            "Detailed analysis notes retained",
            page.locator(".study-notes section").count() == 9
            and not page.locator(".study-notes").evaluate("node => node.open"),
        )
        page.set_viewport_size({"width": 1300, "height": 1000})
        page.screenshot(path=str(ROOT / "report/figures/about_project.png"))
        page.locator("#index-guide").screenshot(
            path=str(ROOT / "report/figures/about_features.png")
        )
        for width in [768, 390]:
            page.set_viewport_size({"width": width, "height": 900})
            check(
                f"About responsive width {width}px",
                page.evaluate("document.documentElement.scrollWidth <= innerWidth"),
            )
        page.locator('.about-header a[href="index.html"]').first.click()
        page.wait_for_function('typeof houseLensSnapshot === "function"')
        check("About returns to working explorer", snap()["stats"]["n"] == 2930)
        preview = browser.new_page(
            viewport={"width": 1500, "height": 1120}, reduced_motion="reduce"
        )
        preview_errors = []
        requests = []
        preview.on("pageerror", lambda e: preview_errors.append(str(e)))
        preview.on("request", lambda r: requests.append(r.url))
        preview.goto((ROOT / "OPEN_HouseLens_v3.html").as_uri(), wait_until="load")
        preview.wait_for_function('typeof houseLensSnapshot==="function"')
        check(
            "offline data and one model load",
            preview.evaluate("houseLensSnapshot().stats.n") == 2930
            and preview.locator("#model").count() == 0,
        )
        preview.locator(".scatter-point").first.focus()
        preview.keyboard.press("Enter")
        check(
            "offline full profile and peers",
            preview.locator("#house-attributes-body tr").count() == 82
            and preview.locator(".open-house").count() > 0,
        )
        check(
            "offline amenities and removed model panels",
            preview.locator(".amenity-cell").count() >= 7
            and preview.locator("#prediction,#residual,#comparison,#coefficients").count()
            == 0,
        )
        preview.select_option("#price-window", "0")
        check(
            "offline peer controls",
            preview.evaluate("houseLensSnapshot().state.priceTolerance") == 0,
        )
        preview.click("#reset")
        preview.select_option("#bedrooms", "3")
        check(
            "offline filters",
            preview.evaluate("houseLensSnapshot().stats.n")
            == sum(r["BedroomAbvGr"] == 3 for r in records),
        )
        check(
            "offline annual chart replaces comparison",
            preview.locator(".yearly-point").count() == 5
            and preview.locator("#comparison").count() == 0,
        )
        preview.locator('a[href="#about-project"]').first.click()
        check(
            "offline About opens from navigation",
            preview.locator("#about-project").evaluate("node => node.open")
            and preview.locator("#about-title").is_visible(),
        )
        check(
            "offline About feature guide embedded",
            guide_targets(preview) == expected_guides,
        )
        preview.locator('#about-project a[href="#main"]').last.click()
        check(
            "offline About returns to explorer",
            preview.evaluate("location.hash") == "#main",
        )
        check(
            "no remote requests in offline preview",
            not any(u.startswith("http") for u in requests),
        )
        check(
            "no browser exceptions in exercised paths",
            not errors and not preview_errors,
            str(errors + preview_errors),
        )
        version = browser.version
        browser.close()
    (ROOT / "docs/browser_checks.json").write_text(
        json.dumps(
            {
                "browser": "Chromium headless shell",
                "version": version,
                "checks": checks,
                "errors": errors + preview_errors,
            },
            indent=2,
        )
        + "\n"
    )
    print(f"{len(checks)} real-browser checks passed in Chromium {version}")


try:
    run()
finally:
    server.shutdown()
