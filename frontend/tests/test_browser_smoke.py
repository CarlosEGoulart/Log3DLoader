"""Browser-level contract tests against the real API and a built frontend."""

import contextlib
import hashlib
import io
import os
import socket
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from urllib.error import URLError
from urllib.request import urlopen

from openpyxl import load_workbook
from playwright.sync_api import expect, sync_playwright


ROOT = Path(__file__).resolve().parents[2]
FRONTEND = ROOT / "frontend"
BACKEND = ROOT / "backend"


def available_port():
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        return listener.getsockname()[1]


def wait_for(url, process):
    deadline = time.monotonic() + 30
    while time.monotonic() < deadline:
        if process.poll() is not None:
            raise AssertionError(f"Server exited before {url} became available")
        try:
            with urlopen(url, timeout=1) as response:
                return response.status
        except URLError:
            time.sleep(0.15)
    raise AssertionError(f"Server did not start: {url}")


class BrowserSmokeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.installation = tempfile.TemporaryDirectory()
        cls.install_root = Path(cls.installation.name)
        try:
            subprocess.run(
                ["npm.cmd" if os.name == "nt" else "npm", "run", "build"],
                cwd=FRONTEND, check=True, stdout=subprocess.DEVNULL,
            )
            wheel_dir = cls.install_root / "wheels"
            wheel_dir.mkdir()
            subprocess.run(
                [sys.executable, "-m", "pip", "wheel", "--no-deps", "--wheel-dir",
                 str(wheel_dir), str(BACKEND)],
                check=True, stdout=subprocess.DEVNULL,
            )
            target = cls.install_root / "site"
            subprocess.run(
                [sys.executable, "-m", "pip", "install", "--no-deps", "--target",
                 str(target), str(next(wheel_dir.glob("log3dloader-*.whl")))],
                check=True, stdout=subprocess.DEVNULL,
            )
        except Exception:
            cls.installation.cleanup()
            raise
        cls.package_env = {
            **os.environ,
            "PYTHONPATH": str(target),
            "LOG3DLOADER_DATA_DIR": str(cls.install_root / "user-data"),
        }
        cls.api_port = available_port()
        cls.web_port = available_port()
        while cls.web_port == cls.api_port:
            cls.web_port = available_port()
        cls.api_url = f"http://127.0.0.1:{cls.api_port}"
        cls.web_url = f"http://127.0.0.1:{cls.web_port}"
        cls.api = subprocess.Popen(
            [sys.executable, "-m", "uvicorn", "log3dloader.api.app:app",
             "--host", "127.0.0.1", "--port", str(cls.api_port)],
            cwd=cls.install_root, env=cls.package_env,
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
        try:
            wait_for(f"{cls.api_url}/api/v1/health", cls.api)
            cls.web = subprocess.Popen(
                ["node", str(FRONTEND / "node_modules" / "vite" / "bin" / "vite.js"),
                 "--host", "127.0.0.1", "--port", str(cls.web_port), "--strictPort"],
                cwd=FRONTEND, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                env={**os.environ, "LOG3D_API_URL": cls.api_url},
            )
            wait_for(cls.web_url, cls.web)
            cls.playwright = sync_playwright().start()
            cls.browser = cls.playwright.chromium.launch(headless=True)
        except Exception:
            cls.tearDownClass()
            raise

    @classmethod
    def tearDownClass(cls):
        for name in ("browser", "playwright"):
            instance = getattr(cls, name, None)
            if instance:
                with contextlib.suppress(Exception):
                    instance.close() if name == "browser" else instance.stop()
        for name in ("web", "api"):
            process = getattr(cls, name, None)
            if process:
                process.terminate()
                with contextlib.suppress(subprocess.TimeoutExpired):
                    process.wait(timeout=5)
                if process.poll() is None:
                    process.kill()
                    process.wait(timeout=5)
        installation = getattr(cls, "installation", None)
        if installation:
            # Windows may briefly keep the subprocess working directory locked
            # after wait() returns, even though all files are already removed.
            for attempt in range(5):
                try:
                    installation.cleanup()
                    break
                except PermissionError:
                    if attempt == 4:
                        raise
                    time.sleep(0.3)

    def test_plan_library_round_trip_with_installed_wheel_and_restart(self):
        for width, height in ((375, 812), (1280, 800)):
            with self.subTest(width=width):
                page = self.browser.new_page(viewport={"width": width, "height": height})
                name = f"Plan {width}"
                try:
                    page.set_default_timeout(10000)
                    # The installed wheel serves the frontend and API from one origin.
                    page.goto(self.api_url)
                    page.get_by_label("Item ID").fill(f"BOX-{width}")
                    page.get_by_label("Stop group").fill("4")
                    page.get_by_role("button", name="Add item").click()
                    with page.expect_response("**/api/v1/plans") as listed:
                        page.get_by_role("button", name="Open plan library").click()
                    self.assertEqual(200, listed.value.status)
                    page.get_by_label("Plan name").fill(name)
                    with page.expect_response("**/api/v1/plans") as created:
                        page.get_by_role("button", name="Create plan").click()
                    self.assertEqual(201, created.value.status)
                    identifier = created.value.json()["id"]
                    self.assertEqual(f"BOX-{width}",
                                     created.value.json()["composition"]["cargo_items"][0]["id"])
                    page.get_by_label("Container ID").fill(f"CT-{width}")
                    with page.expect_response(f"**/api/v1/plans/{identifier}") as saved:
                        page.get_by_role("button", name="Save plan", exact=True).click()
                    self.assertEqual(200, saved.value.status)
                    self.assertEqual(2, saved.value.json()["revision"])
                    self.assertEqual(f"CT-{width}",
                                     saved.value.json()["composition"]["container_template"]["id"])
                    self.assertLessEqual(page.evaluate("document.documentElement.scrollWidth"), width)
                finally:
                    page.close()

        type(self).api.terminate()
        type(self).api.wait(timeout=5)
        type(self).api = subprocess.Popen(
            [sys.executable, "-m", "uvicorn", "log3dloader.api.app:app",
             "--host", "127.0.0.1", "--port", str(self.api_port)],
            cwd=self.install_root, env=self.package_env,
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
        wait_for(f"{self.api_url}/api/v1/health", type(self).api)
        for width in (375, 1280):
            page = self.browser.new_page(viewport={"width": width, "height": 812})
            try:
                page.goto(self.api_url)
                with page.expect_response("**/api/v1/plans") as listed:
                    page.get_by_role("button", name="Open plan library").click()
                plans = listed.value.json()
                self.assertIn(f"Plan {width}", [plan["name"] for plan in plans])
                page.get_by_role("button", name=f"Open Plan {width}").click()
                expect(page.get_by_label("Container ID")).to_have_value(f"CT-{width}")
                self.assertEqual(1, page.get_by_text(f"BOX-{width}", exact=True).count())
                self.assertLessEqual(page.evaluate("document.documentElement.scrollWidth"), width)
            finally:
                page.close()

    def test_export_downloads_deterministic_workbook_from_installed_wheel(self):
        for width, height in ((375, 812), (1280, 800)):
            with self.subTest(width=width):
                page = self.browser.new_page(viewport={"width": width, "height": height})
                try:
                    page.set_default_timeout(8000)
                    page.goto(self.web_url)
                    export = page.get_by_role("button", name="Export xlsx")
                    export.focus()

                    # A draft with no cargo still exports a valid header-only workbook.
                    with page.expect_response("**/api/v1/compositions/export") as response:
                        with page.expect_download() as downloaded:
                            page.keyboard.press("Enter")
                    self.assertEqual(200, response.value.status)
                    self.assertEqual("load-plan.xlsx", downloaded.value.suggested_filename)
                    self.assertEqual([], response.value.request.post_data_json["cargo_items"])
                    empty = load_workbook(io.BytesIO(downloaded.value.path().read_bytes()))
                    self.assertEqual(["Cargo"], empty.sheetnames)
                    self.assertEqual(2, empty.active.max_row)

                    page.get_by_label("Item ID").fill("BOX-1")
                    page.get_by_label("Quantity").fill("3")
                    page.get_by_label("Stop group").fill("4")
                    page.get_by_role("button", name="Add item").click()
                    digests = []
                    for locale in ("en", "pt-BR"):
                        if locale == "pt-BR":
                            page.get_by_label("Language").select_option("pt-BR")
                        button_name = "Export xlsx" if locale == "en" else "Exportar xlsx"
                        with page.expect_response("**/api/v1/compositions/export") as response:
                            with page.expect_download() as downloaded:
                                page.get_by_role("button", name=button_name).click()
                        self.assertEqual(200, response.value.status)
                        self.assertEqual("load-plan.xlsx", downloaded.value.suggested_filename)
                        sent = response.value.request.post_data_json
                        self.assertEqual("CT-1", sent["container_template"]["id"])
                        self.assertEqual([("BOX-1", 3, 4)], [
                            (item["id"], item["quantity"], item["loading_order"])
                            for item in sent["cargo_items"]
                        ])
                        self.assertNotIn("placements", sent)
                        self.assertNotIn("containers", sent)
                        payload = downloaded.value.path().read_bytes()
                        self.assertTrue(payload.startswith(b"PK"))
                        digests.append(hashlib.sha256(payload).hexdigest())
                        workbook = load_workbook(io.BytesIO(payload))
                        self.assertEqual(["Cargo"], workbook.sheetnames)
                        self.assertEqual(("Container", "CT-1", "Max Payload", 20_000_000),
                                         tuple(workbook.active[1][i].value for i in range(4)))
                        self.assertEqual(15, len(tuple(workbook.active.values)[1]))
                        row = tuple(workbook.active.values)[2]
                        self.assertEqual(("BOX-1", None, 1000, 800, 600, 10_000, 3, 30_000, 4),
                                         row[:9])
                        self.assertEqual((
                            "standard_0,standard_90,turn_up_0,turn_up_90,turn_side_0,turn_side_90",
                            12000, 2400, 2600,
                        ), row[11:15])
                        success = ("load-plan.xlsx downloaded." if locale == "en"
                                   else "Arquivo load-plan.xlsx baixado.")
                        page.get_by_role("status").filter(has_text=success).wait_for()
                    self.assertEqual(digests[0], digests[1])
                    self.assertLessEqual(page.evaluate("document.documentElement.scrollWidth"),
                                         width, "Export must not cause horizontal page scrolling")
                finally:
                    page.close()

    def test_export_rejects_invalid_draft_without_downloading(self):
        for width, height in ((375, 812), (1280, 800)):
            with self.subTest(width=width):
                page = self.browser.new_page(viewport={"width": width, "height": height})
                try:
                    page.set_default_timeout(8000)
                    page.goto(self.web_url)
                    page.get_by_label("Item ID").fill("INVALID")
                    page.get_by_label("Length (cm)").last.fill("0.001")
                    page.get_by_role("button", name="Add item").click()
                    downloads = []
                    page.on("download", lambda download: downloads.append(download))
                    with page.expect_response("**/api/v1/compositions/export") as response:
                        page.get_by_role("button", name="Export xlsx").click()
                    self.assertEqual(422, response.value.status)
                    alert = page.get_by_role("alert").filter(has_text="Could not export xlsx.")
                    alert.wait_for()
                    self.assertIn("cargo_items.0.length_cm", alert.inner_text())
                    self.assertIn("must_be_whole_unit", alert.inner_text())
                    self.assertEqual([], downloads)
                    self.assertEqual(0, page.get_by_role("status").filter(
                        has_text="load-plan.xlsx downloaded.").count())
                    self.assertLessEqual(page.evaluate("document.documentElement.scrollWidth"),
                                         width)
                finally:
                    page.close()

    def test_import_export_round_trip_only_applies_after_preview_in_both_viewports(self):
        for width, height in ((375, 812), (1280, 800)):
            with self.subTest(width=width):
                page = self.browser.new_page(viewport={"width": width, "height": height})
                try:
                    page.set_default_timeout(8000)
                    page.goto(self.web_url)
                    page.get_by_label("Container ID").fill("IMPORTED-CT")
                    page.get_by_label("Length (cm)").first.fill("77.5")
                    page.get_by_label("Item ID").fill("XLSX-CARGO")
                    page.get_by_label("Quantity").fill("3")
                    page.get_by_label("Stop group").fill("4")
                    page.get_by_role("button", name="Add item").click()
                    with page.expect_response("**/api/v1/compositions/export") as exported:
                        with page.expect_download() as download:
                            page.get_by_role("button", name="Export xlsx").click()
                    self.assertEqual(200, exported.value.status)
                    workbook = download.value.path().read_bytes()
                    self.assertEqual("load-plan.xlsx", download.value.suggested_filename)
                    self.assertTrue(workbook.startswith(b"PK"))
                    self.assertEqual(
                        "standard_0,standard_90,turn_up_0,turn_up_90,turn_side_0,turn_side_90",
                        load_workbook(io.BytesIO(workbook)).active["L3"].value,
                    )

                    # Replace the draft first; upload alone must not restore it.
                    page.get_by_label("Container ID").fill("CURRENT-CT")
                    page.get_by_role("button", name="Remove item XLSX-CARGO").click()
                    page.get_by_label("Item ID").fill("CURRENT-CARGO")
                    page.get_by_role("button", name="Add item").click()
                    panel = page.get_by_role("region", name="Import load plan")
                    file_input = panel.get_by_label("Choose load-plan.xlsx")
                    file_input.focus()
                    with page.expect_response("**/api/v1/compositions/import/preview") as uploaded:
                        file_input.set_input_files({
                            "name": "load-plan.xlsx",
                            "mimeType": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                            "buffer": workbook,
                        })
                    self.assertEqual(200, uploaded.value.status)
                    self.assertIn("multipart/form-data", uploaded.value.request.headers["content-type"])
                    preview = uploaded.value.json()
                    self.assertEqual("IMPORTED-CT", preview["container_template"]["id"])
                    self.assertEqual(3, preview["cargo_items"][0]["quantity"])
                    self.assertEqual(6, len(preview["cargo_items"][0]["allowed_orientations"]))
                    panel.get_by_text("IMPORTED-CT").wait_for()
                    self.assertIn("XLSX-CARGO", panel.inner_text())
                    self.assertEqual("CURRENT-CT", page.get_by_label("Container ID").input_value())
                    self.assertEqual(1, page.get_by_role("button", name="Edit item CURRENT-CARGO").count())
                    self.assertEqual(0, page.get_by_role("button", name="Edit item XLSX-CARGO").count())
                    apply = panel.get_by_role("button", name="Apply preview")
                    apply.focus()
                    page.keyboard.press("Enter")
                    self.assertEqual("IMPORTED-CT", page.get_by_label("Container ID").input_value())
                    self.assertEqual("77.5", page.get_by_label("Length (cm)").first.input_value())
                    self.assertEqual(1, page.get_by_role("button", name="Edit item XLSX-CARGO").count())
                    self.assertEqual(0, page.get_by_role("button", name="Edit item CURRENT-CARGO").count())
                    self.assertEqual(0, panel.get_by_role("button", name="Apply preview").count())
                    page.get_by_role("button", name="Edit item XLSX-CARGO").click()
                    expect(page.get_by_label("Quantity")).to_have_value("3")
                    expect(page.get_by_label("Stop group")).to_have_value("4")
                    self.assertEqual(6, page.get_by_role(
                        "group", name="Allowed orientations"
                    ).locator("input:checked").count())
                    self.assertLessEqual(page.evaluate("document.documentElement.scrollWidth"), width)

                    page.get_by_label("Language").select_option("pt-BR")
                    translated = page.get_by_role("region", name="Importar plano de carga")
                    self.assertEqual(1, translated.get_by_label("Selecionar load-plan.xlsx").count())
                    self.assertLessEqual(page.evaluate("document.documentElement.scrollWidth"), width)
                finally:
                    page.close()

    def test_import_invalid_workbook_preserves_draft_and_reports_cells_in_both_viewports(self):
        for width, height in ((375, 812), (1280, 800)):
            with self.subTest(width=width):
                page = self.browser.new_page(viewport={"width": width, "height": height})
                try:
                    page.set_default_timeout(8000)
                    page.goto(self.web_url)
                    page.get_by_label("Item ID").fill("CURRENT-CARGO")
                    page.get_by_role("button", name="Add item").click()
                    with page.expect_download() as download:
                        page.get_by_role("button", name="Export xlsx").click()
                    book = load_workbook(io.BytesIO(download.value.path().read_bytes()))
                    book.active["C3"] = "bad dimension"
                    book.active["L3"] = "unknown_orientation"
                    invalid = io.BytesIO()
                    book.save(invalid)
                    book.close()
                    panel = page.get_by_role("region", name="Import load plan")
                    with page.expect_response("**/api/v1/compositions/import/preview") as uploaded:
                        panel.get_by_label("Choose load-plan.xlsx").set_input_files({
                            "name": "load-plan.xlsx",
                            "mimeType": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                            "buffer": invalid.getvalue(),
                        })
                    self.assertEqual(422, uploaded.value.status)
                    body = uploaded.value.json()
                    self.assertEqual("load_plan_import_failed", body["error"])
                    self.assertTrue({"C3", "L3"}.issubset({
                        detail["cell"] for detail in body["details"]
                    }))
                    panel.get_by_role("alert").wait_for()
                    self.assertIn("Cargo!C3", panel.get_by_role("alert").inner_text())
                    self.assertIn("Cargo!L3", panel.get_by_role("alert").inner_text())
                    self.assertEqual(0, panel.get_by_role("button", name="Apply preview").count())
                    self.assertEqual("CT-1", page.get_by_label("Container ID").input_value())
                    self.assertEqual(1, page.get_by_role("button", name="Edit item CURRENT-CARGO").count())
                    page.get_by_label("Language").select_option("pt-BR")
                    translated = page.get_by_role("region", name="Importar plano de carga")
                    self.assertIn("Cargo!C3", translated.get_by_role("alert").inner_text())
                    self.assertIn("Não foi possível importar o plano.", translated.get_by_role("alert").inner_text())
                    self.assertLessEqual(page.evaluate("document.documentElement.scrollWidth"), width)
                finally:
                    page.close()

    def test_real_api_round_trip_in_mobile_and_desktop_browser(self):
        for width, height in ((375, 812), (1280, 800)):
            with self.subTest(width=width):
                page = self.browser.new_page(viewport={"width": width, "height": height})
                try:
                    page.set_default_timeout(8000)
                    page.goto(self.web_url)
                    page.get_by_role("heading", name="Load planner").wait_for()
                    page.get_by_label("Length (cm)").first.fill("77.5")
                    page.get_by_role("button", name="Save container").click()
                    page.get_by_text("Container validated successfully.").wait_for()
                    self.assertIn("77.5", page.locator(".canonical-value").inner_text())
                    page.get_by_label("Item ID").fill("ITEM-1")
                    page.get_by_label("Unit weight (kg)").fill("0.125")
                    page.get_by_role("button", name="Add item").click()
                    page.get_by_role("button", name="Validate composition").click()
                    page.get_by_text("Composition validated successfully.").wait_for()
                    self.assertEqual("0.125", page.locator(".summary dd").nth(2).inner_text())
                    self.assertEqual(6, page.get_by_role("rowheader").count())
                    self.assertLessEqual(
                        page.get_by_role("table", name="Dimensions").evaluate(
                            "(element) => element.getBoundingClientRect().right"
                        ),
                        width,
                        "Orientation table must remain visible within the viewport",
                    )
                    self.assertLessEqual(
                        page.evaluate("document.documentElement.scrollWidth"),
                        width,
                        "Horizontal page scrolling is not allowed",
                    )
                finally:
                    page.close()

    def test_production_backend_serves_ui_assets_and_api_together(self):
        # The production backend must serve the built UI, not merely the API.
        with urlopen(self.api_url, timeout=5) as response:
            html = response.read().decode("utf-8")
            self.assertEqual(200, response.status)
            self.assertIn('<div id="root">', html)
        page = self.browser.new_page()
        try:
            page.set_default_timeout(8000)
            page.goto(self.api_url)
            page.get_by_role("heading", name="Load planner").wait_for()
        finally:
            page.close()

    def test_real_api_rejects_unrepresentable_millimeters_in_browser(self):
        page = self.browser.new_page()
        try:
            page.set_default_timeout(8000)
            page.goto(self.web_url)
            page.get_by_label("Length (cm)").first.fill("0.001")
            page.get_by_role("button", name="Save container").click()
            alert = page.locator(".api-status__error")
            alert.wait_for()
            self.assertIn("length_cm", alert.inner_text())
            self.assertIn("0.001", alert.inner_text())
        finally:
            page.close()

    def test_physical_workspace_corrects_a_collision_against_installed_wheel(self):
        for width, height in ((375, 812), (1280, 800)):
            with self.subTest(width=width):
                page = self.browser.new_page(viewport={"width": width, "height": height})
                try:
                    page.set_default_timeout(3000)
                    page.goto(self.web_url)
                    page.get_by_label("Item ID").fill("A")
                    page.get_by_label("Quantity").fill("2")
                    page.get_by_role("button", name="Add item").click()
                    panel = page.get_by_role("region", name="Physical workspace")
                    panel.wait_for()
                    self.assertEqual(1, panel.get_by_role("row", name="A #1").count())
                    self.assertEqual(1, panel.get_by_role("row", name="A #2").count())
                    for index in (1, 2):
                        panel.get_by_role("button", name=f"Edit placement A #{index}").click()
                        panel.get_by_role("button", name=f"Save placement A #{index}").click()
                    with page.expect_response("**/api/v1/compositions/validate-placements") as request:
                        panel.get_by_role("button", name="Validate placements").click()
                    self.assertEqual(200, request.value.status)
                    panel.get_by_text("Physical conflicts found.").wait_for()
                    self.assertIn("collision", panel.inner_text())
                    panel.get_by_role("button", name="Edit placement A #2").click()
                    panel.get_by_label("X (mm) — A #2").fill("1000")
                    panel.get_by_role("button", name="Save placement A #2").click()
                    with page.expect_response("**/api/v1/compositions/validate-placements") as request:
                        panel.get_by_role("button", name="Validate placements").click()
                    self.assertEqual(200, request.value.status)
                    panel.get_by_text("Physical composition is valid.").wait_for()
                    self.assertEqual(0, panel.get_by_text("Physical conflicts found.").count())
                    self.assertEqual(1, panel.get_by_role("img", name="Plan view").count())
                    self.assertEqual(1, panel.get_by_role("img", name="Elevation view").count())
                    self.assertLessEqual(
                        page.evaluate("document.documentElement.scrollWidth"),
                        width, "The workspace must not cause horizontal scrolling",
                    )
                finally:
                    page.close()

    def test_unloading_workspace_detects_conflict_and_corrects_against_installed_wheel(self):
        for width, height in ((375, 812), (1280, 800)):
            with self.subTest(width=width):
                page = self.browser.new_page(viewport={"width": width, "height": height})
                try:
                    page.set_default_timeout(8000)
                    page.goto(self.web_url)
                    page.get_by_role("heading", name="Load planner").wait_for()
                    unloading = page.get_by_role("region", name="Unloading order")
                    unloading.get_by_text("No stop groups yet.").wait_for()
                    page.get_by_label("Item ID").fill("A")
                    page.get_by_label("Quantity").fill("2")
                    page.get_by_role("button", name="Add item").click()
                    page.get_by_label("Item ID").fill("B")
                    page.get_by_label("Stop group").fill("5")
                    page.get_by_role("button", name="Add item").click()
                    unloading.get_by_role("button", name="Add unloading dependency").click()
                    unloading.get_by_label("Unload first").select_option("A:1")
                    unloading.get_by_label("Keep until unloaded").select_option("B:1")
                    unloading.get_by_role("button", name="Save unloading dependency").click()
                    with page.expect_response(
                        "**/api/v1/compositions/validate-unloading"
                    ) as request:
                        unloading.get_by_role("button", name="Validate unloading").click()
                    self.assertEqual(200, request.value.status)
                    payload = request.value.json()
                    self.assertEqual("partial", payload["coverage"])
                    self.assertFalse(payload["valid"])
                    self.assertIn("group_order_conflict", {
                        violation["code"] for violation in payload["violations"]
                    })
                    unloading.get_by_text("Unloading coverage is partial.").wait_for()
                    unloading.get_by_text("Stop group conflict.").wait_for()
                    self.assertIn("group_order_conflict", unloading.inner_text())
                    order = unloading.get_by_role("list", name="Unload groups, highest first")
                    self.assertIn("Group 5", order.inner_text())
                    self.assertIn("Group 1", order.inner_text())
                    self.assertLessEqual(
                        order.evaluate(
                            "(element) => element.getBoundingClientRect().right"
                        ),
                        width,
                        "The group order must remain visible within the viewport",
                    )

                    # Correcting the stop group invalidates the result and keeps draft data.
                    page.get_by_role("button", name="Edit item A").click()
                    page.get_by_label("Stop group").fill("5")
                    page.get_by_role("button", name="Save item").click()
                    unloading.get_by_text("Unloading coverage is partial.").wait_for(
                        state="detached"
                    )
                    self.assertEqual(0, unloading.get_by_text("Stop group conflict.").count())
                    with page.expect_response(
                        "**/api/v1/compositions/validate-unloading"
                    ) as request:
                        unloading.get_by_role("button", name="Validate unloading").click()
                    self.assertEqual(200, request.value.status)
                    unloading.get_by_text("Unloading coverage is partial.").wait_for()
                    self.assertEqual(0, unloading.get_by_text("Stop group conflict.").count())

                    # Positioning every piece upgrades coverage to a complete valid result.
                    physical = page.get_by_role("region", name="Physical workspace")
                    for label in ("A #1", "A #2", "B #1"):
                        physical.get_by_role("button", name=f"Edit placement {label}").click()
                        physical.get_by_role("button", name=f"Save placement {label}").click()
                    with page.expect_response(
                        "**/api/v1/compositions/validate-unloading"
                    ) as request:
                        unloading.get_by_role("button", name="Validate unloading").click()
                    self.assertEqual(200, request.value.status)
                    self.assertTrue(request.value.json()["valid"])
                    unloading.get_by_text("Unloading groups are valid.").wait_for()
                    self.assertEqual(0, unloading.get_by_text(
                        "Unloading coverage is partial.").count())

                    # The localized panel keeps technical codes and the valid status.
                    page.get_by_label("Language").select_option("pt-BR")
                    translated = page.get_by_role("region", name="Ordem de descarga")
                    translated.get_by_text("Grupos de descarga válidos.").wait_for()
                    self.assertLessEqual(
                        page.evaluate("document.documentElement.scrollWidth"),
                        width,
                        "The unloading panel must not cause horizontal scrolling",
                    )
                finally:
                    page.close()

    def test_packing_workspace_runs_solver_and_reports_outside_pieces_in_both_viewports(self):
        for width, height in ((375, 812), (1280, 800)):
            with self.subTest(width=width):
                page = self.browser.new_page(viewport={"width": width, "height": height})
                try:
                    page.set_default_timeout(8000)
                    page.goto(self.web_url)
                    page.get_by_role("heading", name="Load planner").wait_for()
                    packing = page.get_by_role("region", name="Packing")
                    physical = page.get_by_role("region", name="Physical workspace")
                    packing.get_by_text("No packing result yet.").wait_for()

                    # A single small item packs into one container and fills the draft.
                    page.get_by_label("Item ID").fill("A")
                    page.get_by_label("Quantity").fill("2")
                    page.get_by_role("button", name="Add item").click()
                    with page.expect_response("**/api/v1/compositions/pack") as request:
                        packing.get_by_role("button", name="Run packing").click()
                    self.assertEqual(200, request.value.status)
                    packing.get_by_text("Packing complete.").wait_for()
                    payload = request.value.json()
                    self.assertEqual(1, len(payload["containers"]))
                    self.assertEqual([], payload["outside"])
                    self.assertEqual("proven", payload["optimality"])
                    self.assertIn("Minimum container count proven.", packing.inner_text())
                    self.assertEqual(0, packing.get_by_role("combobox", name="Container").count())
                    for label in ("A #1", "A #2"):
                        self.assertNotIn(
                            "Not placed", physical.get_by_role("row", name=label).inner_text()
                        )

                    # A piece longer than the container is reported outside, never placed.
                    page.get_by_label("Item ID").fill("TOOLONG")
                    page.get_by_label("Length (cm)").last.fill("2000")
                    page.get_by_role("button", name="Add item").click()
                    with page.expect_response("**/api/v1/compositions/pack") as request:
                        packing.get_by_role("button", name="Run packing").click()
                    self.assertEqual(200, request.value.status)
                    payload = request.value.json()
                    self.assertEqual(
                        [{"piece": {"cargo_item_id": "TOOLONG", "piece_index": 1},
                          "code": "piece_outside_container"}],
                        payload["outside"],
                    )
                    outside = packing.get_by_role("list", name="Pieces outside containers")
                    outside.wait_for()
                    self.assertIn("TOOLONG #1", outside.inner_text())
                    self.assertIn("piece_outside_container", outside.inner_text())
                    self.assertIn(
                        "Not placed", physical.get_by_role("row", name="TOOLONG #1").inner_text()
                    )

                    # Exact-fit boxes open more containers and enable the selector.
                    page.get_by_label("Item ID").fill("BOX")
                    page.get_by_label("Length (cm)").last.fill("1200")
                    page.get_by_label("Width (cm)").last.fill("240")
                    page.get_by_label("Height (cm)").last.fill("260")
                    page.get_by_label("Quantity").fill("2")
                    page.get_by_role("button", name="Add item").click()
                    with page.expect_response("**/api/v1/compositions/pack") as request:
                        packing.get_by_role("button", name="Run packing").click()
                    self.assertEqual(200, request.value.status)
                    payload = request.value.json()
                    selector = packing.get_by_role("combobox", name="Container")
                    selector.wait_for()
                    self.assertEqual(
                        len(payload["containers"]),
                        selector.locator("option").count(),
                    )
                    self.assertGreaterEqual(len(payload["containers"]), 2)
                    self.assertNotIn(
                        "TOOLONG",
                        {placed["piece"]["cargo_item_id"]
                         for container in payload["containers"]
                         for placed in container["placements"]},
                    )

                    # The localized panel follows the API verdict, without
                    # presuming that this larger search always finishes.
                    page.get_by_label("Language").select_option("pt-BR")
                    translated = page.get_by_role("region", name="Empacotamento")
                    translated.get_by_role("button", name="Executar empacotamento").wait_for()
                    with page.expect_response("**/api/v1/compositions/pack") as request:
                        translated.get_by_role("button", name="Executar empacotamento").click()
                    self.assertEqual(200, request.value.status)
                    translated.get_by_text("Empacotamento concluído.").wait_for()
                    translated_status = (
                        "Número mínimo de containers comprovado."
                        if request.value.json()["optimality"] == "proven"
                        else "Optimalidade não provada."
                    )
                    self.assertIn(translated_status, translated.inner_text())
                    outside_pt = translated.get_by_role("list", name="Peças fora dos containers")
                    self.assertIn("piece_outside_container", outside_pt.inner_text())
                    self.assertLessEqual(
                        page.evaluate("document.documentElement.scrollWidth"),
                        width,
                        "The packing panel must not cause horizontal scrolling",
                    )
                finally:
                    page.close()

    def test_packing_proof_matches_installed_wheel_in_both_viewports_and_locales(self):
        for width, height in ((375, 812), (1280, 800)):
            with self.subTest(width=width):
                page = self.browser.new_page(viewport={"width": width, "height": height})
                try:
                    page.set_default_timeout(8000)
                    page.goto(self.web_url)
                    page.get_by_role("heading", name="Load planner").wait_for()
                    packing = page.get_by_role("region", name="Packing")
                    page.get_by_label("Item ID").fill("A")
                    page.get_by_label("Quantity").fill("2")
                    page.get_by_role("button", name="Add item").click()

                    # A small composition has a real proof, not a frontend guess.
                    run = packing.get_by_role("button", name="Run packing")
                    run.focus()
                    with page.expect_response("**/api/v1/compositions/pack") as request:
                        page.keyboard.press("Enter")
                    self.assertEqual(200, request.value.status)
                    proven = request.value.json()
                    self.assertEqual("proven", proven["optimality"])
                    self.assertEqual(1, len(proven["containers"]))
                    self.assertEqual([], proven["outside"])
                    self.assertTrue(proven["proof"]["completed"])
                    self.assertGreater(proven["proof"]["explored"], 0)
                    self.assertLessEqual(
                        proven["proof"]["explored"], proven["proof"]["budget"]
                    )
                    packing.locator('[role="status"]').filter(
                        has_text="Minimum container count proven."
                    ).wait_for()
                    self.assertIn(
                        f"Proof search: {proven['proof']['explored']} of "
                        f"{proven['proof']['budget']} configurations explored.",
                        packing.inner_text(),
                    )
                    self.assertIn(
                        "The exact search established the minimum.", packing.inner_text()
                    )
                    self.assertNotIn("Optimality not proven.", packing.inner_text())

                    # Editing invalidates the old verdict; >12 pieces skip proof.
                    page.get_by_role("button", name="Edit item A").click()
                    page.get_by_label("Quantity").fill("13")
                    page.get_by_role("button", name="Save item").click()
                    packing.locator('[role="status"]').filter(
                        has_text="Minimum container count proven."
                    ).wait_for(state="detached")
                    packing.get_by_text("No packing result yet.").wait_for()
                    with page.expect_response("**/api/v1/compositions/pack") as request:
                        packing.get_by_role("button", name="Run packing").click()
                    self.assertEqual(200, request.value.status)
                    unproven = request.value.json()
                    self.assertEqual("not_proven", unproven["optimality"])
                    self.assertEqual(
                        {"budget", "explored", "completed"}, set(unproven["proof"])
                    )
                    self.assertFalse(unproven["proof"]["completed"])
                    self.assertEqual(0, unproven["proof"]["explored"])
                    self.assertEqual(13, unproven["totals"]["piece_count"])
                    self.assertEqual(
                        13,
                        sum(len(box["placements"]) for box in unproven["containers"]),
                    )
                    packing.locator('[role="status"]').filter(
                        has_text="Optimality not proven."
                    ).wait_for()
                    self.assertIn(
                        f"Proof search: 0 of {unproven['proof']['budget']} "
                        "configurations explored.",
                        packing.inner_text(),
                    )
                    self.assertIn(
                        "Exact proof not attempted for this composition.",
                        packing.inner_text(),
                    )
                    self.assertNotIn(
                        "Minimum container count proven.", packing.inner_text()
                    )

                    # Localizing an existing result must not submit another pack.
                    pack_requests = []
                    page.on(
                        "request",
                        lambda request: pack_requests.append(request)
                        if request.url.endswith("/api/v1/compositions/pack") else None,
                    )
                    page.get_by_label("Language").select_option("pt-BR")
                    translated = page.get_by_role("region", name="Empacotamento")
                    translated.locator('[role="status"]').filter(
                        has_text="Optimalidade não provada."
                    ).wait_for()
                    self.assertIn(
                        f"Busca da prova: 0 de {unproven['proof']['budget']} "
                        "configurações exploradas.",
                        translated.inner_text(),
                    )
                    self.assertIn(
                        "Prova exata não executada para esta composição.",
                        translated.inner_text(),
                    )
                    self.assertEqual([], pack_requests)
                    self.assertLessEqual(
                        page.evaluate("document.documentElement.scrollWidth"),
                        width, "The proof indicator must not cause horizontal scrolling",
                    )
                finally:
                    page.close()

    def test_multiple_physical_violations_are_accessible_and_localized_in_both_viewports(self):
        for width, height in ((375, 812), (1280, 800)):
            with self.subTest(width=width):
                page = self.browser.new_page(viewport={"width": width, "height": height})
                try:
                    page.set_default_timeout(5000)
                    page.goto(self.web_url)
                    page.get_by_label("Maximum payload (kg)").fill("1")
                    page.get_by_label("Item ID").fill("A")
                    page.get_by_label("Quantity").fill("2")
                    page.get_by_role("button", name="Add item").click()
                    panel = page.get_by_role("region", name="Physical workspace")
                    panel.get_by_role("button", name="Edit placement A #1").click()
                    panel.get_by_label("X (mm) — A #1").fill("-1")
                    panel.get_by_role("button", name="Save placement A #1").click()
                    with page.expect_response("**/api/v1/compositions/validate-placements") as request:
                        panel.get_by_role("button", name="Validate placements").click()
                    self.assertEqual(200, request.value.status)
                    payload = request.value.json()
                    self.assertFalse(payload["valid"])
                    self.assertTrue({
                        "out_of_bounds", "piece_unplaced", "piece_over_payload",
                        "total_over_payload",
                    }.issubset({v["code"] for v in payload["violations"]}))
                    panel.get_by_text("Physical conflicts found.").wait_for()
                    self.assertIn("out_of_bounds", panel.inner_text())
                    panel.get_by_role("button", name="A #2 — Piece has no placement.").focus()
                    page.keyboard.press("Enter")
                    self.assertEqual(
                        "true", panel.get_by_role("row", name="A #2").get_attribute("aria-selected")
                    )
                    self.assertEqual(1, panel.get_by_role("img", name="Plan view").count())
                    self.assertEqual(1, panel.get_by_role("img", name="Elevation view").count())
                    page.get_by_label("Language").select_option("pt-BR")
                    translated = page.get_by_role("region", name="Área física")
                    translated.get_by_text("Conflitos físicos encontrados.").wait_for()
                    self.assertIn("Peça sem posição.", translated.inner_text())
                    self.assertIn("piece_unplaced", translated.inner_text())
                    self.assertLessEqual(
                        page.evaluate("document.documentElement.scrollWidth"),
                        width, "Violations and 2D views must not overflow",
                    )
                finally:
                    page.close()


if __name__ == "__main__":
    unittest.main()
