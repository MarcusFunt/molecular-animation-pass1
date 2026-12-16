"""Check locally served BioADK comparison panes using Playwright and Mol*."""

import argparse
from datetime import datetime, timezone
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import threading
from urllib.parse import urlparse


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("comparison", type=Path)
    parser.add_argument("--browser-executable")
    parser.add_argument("--evidence", type=Path, required=True, help="new JSON file")
    parser.add_argument("--screenshot", type=Path, help="new PNG file")
    parser.add_argument("--expect-label")
    args = parser.parse_args()
    root = args.comparison.resolve()
    if args.evidence.exists() or (args.screenshot and args.screenshot.exists()):
        raise FileExistsError("evidence and screenshot paths must be new")
    from playwright.sync_api import sync_playwright
    from bioadk.compare_view import verify_comparison
    manifest = json.loads((root / "comparison.json").read_text(encoding="utf-8"))
    if not verify_comparison(manifest, directory=root) or not (root / "viewer").is_dir():
        raise ValueError("install and verify the pinned local viewer first")
    server = ThreadingHTTPServer(("127.0.0.1", 0), partial(QuietHandler, directory=str(root)))
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    origin = f"http://127.0.0.1:{server.server_port}"
    evidence = {"tested_at": datetime.now(timezone.utc).isoformat(),
                "comparison_sha256": manifest["comparison_sha256"], "panes": [], "external_requests": [],
                "page_errors": []}
    try:
        with sync_playwright() as playwright:
            kwargs = {"headless": True, "args": ["--use-angle=swiftshader", "--enable-unsafe-swiftshader"]}
            if args.browser_executable:
                kwargs["executable_path"] = args.browser_executable
            browser = playwright.chromium.launch(**kwargs)
            page = browser.new_page(viewport={"width": 1440, "height": 900}, device_scale_factor=1)
            page.on("pageerror", lambda error: evidence["page_errors"].append(str(error)))
            def route(request_route):
                url = request_route.request.url
                if url.startswith(origin + "/") or url.startswith(("data:", "blob:")):
                    request_route.continue_()
                else:
                    evidence["external_requests"].append(url)
                    request_route.abort()
            page.route("**/*", route)
            page.goto(origin + "/index.html", wait_until="domcontentloaded", timeout=90000)
            page.locator("article iframe").nth(len(manifest["candidates"]) - 1).wait_for(timeout=90000)
            frames = [f for f in page.frames if f != page.main_frame and "viewer.html?" in f.url]
            if len(frames) != len(manifest["candidates"]):
                raise AssertionError("unexpected number of viewer frames")
            for frame in frames:
                frame.wait_for_function("window.bioadkViewerReady || window.bioadkViewerError", timeout=180000)
                error = frame.evaluate("window.bioadkViewerError || null")
                if error:
                    raise AssertionError("Mol* load failed: " + error)
                canvas = frame.locator("canvas").first
                canvas.wait_for(timeout=30000)
                details = frame.evaluate("""() => {
                  const p=window.bioadkViewer.plugin;
                  return {structures:p.managers.structure.hierarchy.current.structures.length,
                    cells:Array.from(p.state.data.cells.values()).map(c=>c.obj?.label||'').filter(Boolean),
                    camera:p.canvas3d?.camera?.getSnapshot?.().position||null};
                }""")
                if details["structures"] < 1:
                    raise AssertionError("Mol* loaded no structure")
                if args.expect_label and "MVS Custom Label" not in details["cells"]:
                    raise AssertionError("Mol* did not load the annotation label")
                box = canvas.bounding_box()
                if not box or box["width"] < 30 or box["height"] < 30:
                    raise AssertionError("viewer canvas is not visible")
                before = details["camera"]
                page.mouse.move(box["x"] + box["width"] * .45, box["y"] + box["height"] * .5)
                page.mouse.down()
                page.mouse.move(box["x"] + box["width"] * .65, box["y"] + box["height"] * .55, steps=8)
                page.mouse.up()
                page.wait_for_timeout(500)
                after = frame.evaluate("window.bioadkViewer.plugin.canvas3d?.camera?.getSnapshot?.().position||null")
                details["camera_changed_after_drag"] = before is not None and after is not None and before != after
                if not details["camera_changed_after_drag"]:
                    raise AssertionError("viewer camera did not respond to drag")
                details.pop("camera")
                evidence["panes"].append(details)
            if args.expect_label and args.expect_label not in page.locator("#panels").inner_text():
                raise AssertionError("annotation text is missing from comparison")
            if evidence["external_requests"] or evidence["page_errors"]:
                raise AssertionError("viewer made external requests or raised page errors")
            if args.screenshot:
                page.screenshot(path=str(args.screenshot), full_page=True)
            browser.close()
        evidence["status"] = "passed"
    except Exception as exc:
        evidence["status"] = "failed"
        evidence["error"] = f"{type(exc).__name__}: {exc}"
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)
        with args.evidence.open("x", encoding="utf-8") as stream:
            json.dump(evidence, stream, indent=2)
            stream.write("\n")
    print(json.dumps({k: v for k, v in evidence.items() if k != "panes"}, indent=2))
    if evidence["status"] != "passed":
        raise SystemExit(1)


if __name__ == "__main__":
    main()
