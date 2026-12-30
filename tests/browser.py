"""Optional real browser smoke test using an isolated local application."""

import hashlib
import json
import os
import secrets
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

from playwright.sync_api import sync_playwright

from analytics import totals

with tempfile.TemporaryDirectory() as temp:
    env = dict(os.environ, PM_HOME=temp)
    env.pop("PM_POSTGRES", None)
    process = subprocess.Popen([sys.executable, "server.py"], env=env)
    try:
        url = "http://127.0.0.1:8787/"
        for _ in range(400):
            if process.poll() is not None:
                raise RuntimeError("Test server stopped")
            try:
                urllib.request.urlopen(url, timeout=1).close()
                break
            except OSError:
                time.sleep(0.1)
        accounts = json.loads((Path(temp) / "accounts.json").read_text())
        with sync_playwright() as pw:
            b = pw.chromium.launch(
                executable_path=os.getenv("CHROME"), args=["--disable-gpu"] + os.getenv("CHROME_ARGS", "").split()
            )
            page = b.new_page()
            errors = []
            page.on("pageerror", lambda exc: errors.append(str(exc)))
            page.goto(url)
            page.locator("input").fill(accounts["reviewer:analyst"])
            page.get_by_text("Sign in", exact=True).click()
            page.get_by_text("Run 10,000-employee demo").click()
            page.get_by_text("240 results").wait_for()
            page.get_by_label("Review status").select_option("Pending")
            page.get_by_label("Check", exact=True).select_option("Missing payment")
            page.get_by_label("Currency", exact=True).select_option("USD")
            count = page.locator("tbody tr").count()
            assert 0 < count < 40
            with page.expect_download() as filtered:
                page.get_by_text("Filtered CSV", exact=True).click()
            filtered_path = Path(temp) / "filtered.csv"
            filtered.value.save_as(filtered_path)
            assert [row[:4] for row in totals(filtered_path)] == [
                ("USD", "Missing payment", "money", count)
            ]
            page.get_by_text("Clear filters").click()
            page.get_by_text("240 results").wait_for()
            page.get_by_text("History", exact=True).click()
            page.get_by_text("Input hashes (SHA-256)").click()
            assert page.locator("details code").count() == 4
            assert hashlib.sha256(Path("examples/approved.csv").read_bytes()).hexdigest() in page.locator("details").inner_text()
            page.get_by_text("Findings", exact=True).click()
            page.get_by_placeholder("Search ID, rule, currency").fill("E00001")
            page.get_by_text("E00001", exact=True).click()
            page.get_by_placeholder("Decision and evidence").fill(
                "Synthetic demo evidence"
            )
            page.get_by_text("Accept variance").click()
            page.locator("td em").get_by_text("Accepted").wait_for()
            with page.expect_download() as d:
                page.get_by_text("CSV", exact=True).click()
            path = Path(temp) / "out.csv"
            d.value.save_as(path)
            assert sum(x[3] for x in totals(path)) == 240
            page.set_viewport_size({"width": 390, "height": 844})
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
            page.get_by_text("New run").click()
            for k in ["approved", "proposed", "parallel", "previous"]:
                page.locator(f"input[name={k}]").set_input_files(f"examples/{k}.csv")
            for field in ("previous", "parallel"):
                optional = page.locator(f"input[name={field}]")
                optional.set_input_files({"name":"empty.csv", "mimeType":"text/csv", "buffer":b""})
                page.get_by_text("Verify files").click()
                page.get_by_text(
                    f"The {field} CSV is empty. Choose a populated file or clear this field.",
                    exact=True
                ).wait_for(timeout=2500)
                optional.set_input_files(f"examples/{field}.csv")
            page.get_by_text("Verify files").click()
            page.get_by_text("240 results").wait_for()
            page.get_by_text("New run").click()
            page.locator("input[name=approved]").set_input_files("examples/approved.csv")
            page.locator("input[name=proposed]").set_input_files("examples/parallel.csv")
            page.get_by_text("Verify files").click()
            page.locator(".metrics").wait_for()
            assert page.locator(".metrics strong").all_text_contents() == ["10,000","0","0","0"]
            # Rotation invalidates the next request and must dismiss the open report.
            accounts["reviewer:analyst"] = secrets.token_urlsafe(32)
            (Path(temp) / "accounts.json").write_text(json.dumps(accounts))
            page.get_by_title("Refresh", exact=True).click()
            page.get_by_text("Invalid access key", exact=True).wait_for()
            assert page.locator(".metrics").count() == 0
            assert page.locator('input[type="password"]').input_value() == ""
            page.locator("input").fill(accounts["manager:lead"])
            page.get_by_text("Sign in", exact=True).click()
            page.get_by_text("Manager controls", exact=True).wait_for()
            page.get_by_text("Sign out", exact=True).click()
            page.locator('input[type="password"]').wait_for()
            page.locator("input").fill(accounts["employee:E00001"])
            page.get_by_text("Sign in", exact=True).click()
            page.get_by_text("Refresh open runs").click()
            page.get_by_label("Correction details").fill("Check my overtime")
            page.get_by_text("Send request").click()
            page.get_by_text("Request received.").wait_for()
            page.get_by_text("Sign out", exact=True).click()
            page.locator("input").fill(accounts["manager:lead"])
            page.get_by_text("Sign in", exact=True).click()
            draft = page.get_by_placeholder("Approval note")
            draft.fill("Awaiting review")
            page.get_by_role("cell", name="Employee request", exact=True).click()
            page.get_by_label("Close finding").click()
            assert draft.input_value() == "Awaiting review"
            # Another manager removes the current report while it is open.
            run_id = page.get_by_label("Run", exact=True).input_value()
            response = page.request.delete(
                f"{url}api/{run_id}?version=2",
                headers={"Authorization": "Bearer " + accounts["manager:lead"]},
            )
            assert response.ok, response.status
            page.get_by_title("Refresh", exact=True).click()
            page.get_by_text("240 results").wait_for()
            assert page.get_by_label("Run", exact=True).input_value() != run_id
            assert not errors, errors
            print("Browser workflow passed", b.version)
            b.close()
    finally:
        process.terminate()
        process.wait()
