"""Offline acceptance for the TL015 library. Use --uhd to refresh the gallery still."""
from pathlib import Path
import argparse
import hashlib
import json
import math

from playwright.sync_api import sync_playwright


ROOT = Path(__file__).resolve().parents[1]
HTML = ROOT / "Tongling.html"
OUT = ROOT / "review" / "fureng"
LIBRARY = "TL015"


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def require(ok, message):
    if not ok:
        raise AssertionError(message)


def settle(page):
    # Wait for the resize event and at least one complete rendered frame.
    page.evaluate("""() => new Promise(done =>
        requestAnimationFrame(() => requestAnimationFrame(() => done(true))))""")


def exercise(page, report, gallery):
    scene = json.loads((ROOT / "data/metadata/viewer.json").read_text("utf-8-sig"))["scenes"][0]
    assets = {a["id"]: a for a in scene["assets"]}
    library = assets[LIBRARY]
    require("图书馆" in library["name"], "Unexpected TL015 asset")
    uri = HTML.as_uri()
    page.goto(uri + "#" + LIBRARY, wait_until="domcontentloaded", timeout=90000)
    page.wait_for_function("() => window.campusQA?.ready", timeout=90000)
    page.set_default_timeout(12000)

    def check(asset_id=LIBRARY, solo=False, ui=True):
        settle(page)
        state = page.evaluate("campusQA.info()")
        selected = assets[asset_id]
        require(state["selected"] == asset_id and state["mode"] == "orbit", "Incorrect selection")
        require(state["isolated"] == (asset_id if solo else None), "Incorrect isolation")
        require(state["assets"] == len(assets) and not state["missing"], "Missing scene assets")
        require(state["triangles"] > 0 and state["calls"] > 0, "No rendered geometry")
        require(page.url.endswith("#" + asset_id), "Incorrect location fragment")
        require(page.locator("#scenes").input_value() == asset_id, "Stale place menu")
        if ui:
            require(page.locator("#assetTitle").inner_text() == selected["name"], "Incorrect title")
            require(page.locator("#details").is_visible(), "Details not visible")
            require(page.locator("#isolate").get_attribute("aria-pressed") == str(solo).lower(),
                    "Incorrect details action")
        for key in ("camera", "target"):
            source = "solo" + key.title() if solo else key
            require(math.dist(state[key], selected[source]) < .01, "Incorrect ENU " + source)
        if not ui:
            expected = selected["soloFov" if solo else "fov"]
            require(abs(state["fov"] - expected) < .001, "Wrong unadjusted field of view")
        return {k: state[k] for k in ("camera", "target", "fov", "width", "height",
                                      "selected", "isolated", "triangles", "calls")}

    def capture(name, solo=False, ui=True):
        info = check(solo=solo, ui=ui)
        size = page.viewport_size
        require((info["width"], info["height"]) == (size["width"], size["height"]),
                "Render resolution mismatch")
        dst = OUT / name
        page.screenshot(path=str(dst), quality=95, timeout=45000)
        report["images"][name] = dict(info, sha256=digest(dst))

    capture("desktop.jpg")
    report["direct"] = "#" + LIBRARY
    page.locator("#isolate").click()
    capture("desktop_solo.jpg", solo=True)
    page.evaluate("campusQA.ui(false)")
    report["solo_camera"] = check(solo=True, ui=False)
    page.evaluate("campusQA.ui(true)")
    page.locator("#isolate").click()
    check()
    page.evaluate("campusQA.ui(false)")
    report["front_camera"] = check(ui=False)
    if gallery:
        page.set_viewport_size({"width": 3840, "height": 2160})
        capture("辅礽图书馆_4K.jpg", ui=False)
        page.set_viewport_size({"width": 1920, "height": 1080})
    page.evaluate("campusQA.ui(true)")

    # The same file must accept a second hash and restore the library through
    # the visible selector, including the correct camera for the other asset.
    page.goto(uri + "#TL002", wait_until="domcontentloaded", timeout=90000)
    page.wait_for_function("() => campusQA.info().selected === 'TL002'")
    report["other_place"] = check("TL002")
    page.locator("#scenes").select_option(value=LIBRARY)
    check()
    report["selector"] = LIBRARY

    page.locator("#index").click()
    search = page.locator("#search")
    for key in ["辅礽", "辅礽图书馆", "图书馆", "阅览中心", "Fureng Library",
                "fu reng tu shu guan", "FRTSG", "tl-015", library["anchor"]]:
        search.fill(key)
        actual = page.locator("#placeList code").all_text_contents()
        lookup = page.evaluate("q => campusQA.search(q).map(a => a.id)", key)
        require(actual.count(LIBRARY) == 1 and sorted(actual) == sorted(lookup),
                "Search mismatch: " + key)
        report["queries"][key] = actual
    search.fill("辅礽图书馆")
    require(page.locator("#placeList code").all_text_contents() == [LIBRARY],
            "Full name is ambiguous")
    search.press("Enter")
    check()

    page.set_viewport_size({"width": 390, "height": 844})
    capture("mobile.jpg")
    page.locator("#isolate").click()
    capture("mobile_solo.jpg", solo=True)
    page.locator("#isolate").click()
    check()
    page.locator("#home").click()
    settle(page)
    require(not page.evaluate("campusQA.info().selected || campusQA.info().isolated || location.hash"),
            "Home did not reset the viewer")
    report["home"] = True
    page.set_viewport_size({"width":1600,"height":900})
    page.evaluate("campusQA.focus('TL015')")
    page.locator("#close").click()
    settle(page)
    page.mouse.click(800,447)
    settle(page)
    report["picked"]=page.evaluate("campusQA.info().selected")
    require(report["picked"]==LIBRARY, "Library facade ray missed")
    page.evaluate("campusQA.walk()")
    settle(page)
    walk=page.evaluate("campusQA.info()")
    require(walk["mode"]=="walk" and math.dist(walk['camera'],library['walkCamera'])<.02,"Wrong walk spawn")
    report["walk_start"]=walk["camera"]
    page.keyboard.down('w')
    page.wait_for_timeout(600)
    page.keyboard.up('w')
    pos=page.evaluate("campusQA.info().camera")
    require(math.dist(pos,walk["camera"])>.1,"Walk must move near library")
    report["walk_after"]=pos
    page.screenshot(path=str(OUT/"walk.jpg"),quality=94)
    require(not report["errors"] and not report["external_requests"], "Offline browser errors")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--uhd", action="store_true", help="Also replace the clean 4K gallery view")
    args = parser.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    report = {"file": HTML.name, "sha256": digest(HTML), "pass": False, "offline": True,
              "queries": {}, "images": {}, "errors": [], "external_requests": []}
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True, args=["--enable-webgl"])
        report["browser"] = "Chrome " + browser.version
        try:
            page = browser.new_page(viewport={"width": 1920, "height": 1080},
                                    device_scale_factor=1, offline=True, reduced_motion="reduce")
            page.on("pageerror", lambda e: report["errors"].append(str(e).splitlines()[0][:250]))
            page.on("request", lambda r: report["external_requests"].append(r.url.split("?")[0])
                    if r.url.startswith(("http:", "https:", "ws:", "wss:")) else None)
            exercise(page, report, args.uhd)
            report["pass"] = True
        finally:
            browser.close()
            (OUT / "checks.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n",
                                               encoding="utf-8")
    print("TL015 PASS", len(report["queries"]), "queries,", len(report["images"]), "screenshots")


if __name__ == "__main__":
    main()
