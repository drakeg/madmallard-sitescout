import tempfile
import unittest
from pathlib import Path

from app.builder_benchmark import evaluate_export, load_briefs, safe_artifact_path


class BuilderBenchmarkTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.briefs = load_briefs()

    def write_site(self, brief, *, missing=None, include_form=True):
        for page in brief["required_pages"]:
            if page == missing:
                continue
            target = self.root / page
            target.parent.mkdir(parents=True, exist_ok=True)
            form = ('<form method="post" action="/api/test-inquiry">'
                    '<input name="name"><input name="email"><textarea name="message"></textarea></form>'
                    if page == brief["form_page"] and include_form else "")
            nav = '<nav>' + ''.join(
                '<a href="/' + p.removesuffix('index.html') + '">' + p + '</a>'
                for p in brief["required_pages"] if p != "index.html"
            ) + '</nav>' if page == "index.html" else ""
            target.write_text(
                '<!doctype html><html><head><title>Fictional example</title>'
                '<meta name="viewport" content="width=device-width,initial-scale=1">'
                '</head><body><h1>Fictional site</h1>' + nav + form + '</body></html>',
                encoding="utf-8",
            )

    def test_all_three_briefs_are_identical_in_structure(self):
        self.assertEqual(set(self.briefs), {"contractor", "cafe", "rv-repair"})
        for item in self.briefs.values():
            self.assertEqual(len(item["required_pages"]), 3)
            self.assertIn(item["form_page"], item["required_pages"])
            self.assertEqual(set(item["form_fields"]), {"name", "email", "message"})

    def test_static_success_is_not_functional_or_license_verification(self):
        brief = self.briefs["contractor"]
        self.write_site(brief)
        report = evaluate_export(self.root, brief)
        self.assertEqual(report["totals"]["fail"], 0)
        self.assertGreater(report["totals"]["pass"], 0)
        self.assertEqual(report["form_delivery"], "unverified")
        self.assertEqual(report["browser_functionality"], "unverified")
        self.assertEqual(report["license_clearance"], "unverified")
        self.assertEqual(report["provider_cost"], "unmeasured")
        self.assertTrue(any("Synthetic inquiry" in gate for gate in report["manual_gates"]))

    def test_missing_page_and_form_are_reported_as_static_failures(self):
        brief = self.briefs["rv-repair"]
        self.write_site(brief, missing="services/index.html", include_form=False)
        report = evaluate_export(self.root, brief)
        bad = {(c["page"], c["check"]) for c in report["static_checks"] if c["status"] == "fail"}
        self.assertIn(("services/index.html", "page-present"), bad)
        self.assertIn(("request-service/index.html", "form-markup"), bad)
        self.assertNotEqual(report["totals"]["fail"], 0)

    def test_rejects_path_escape_and_html_symlink(self):
        for path in ("../outside.html", "/root.html", "a/../../b.html", "test\\evil.html"):
            with self.subTest(path=path), self.assertRaises(ValueError):
                safe_artifact_path(path)
        brief = self.briefs["cafe"]
        self.write_site(brief)
        extra = self.root / "outside.html"
        extra.symlink_to(self.root / "index.html")
        with self.assertRaises(ValueError):
            evaluate_export(self.root, brief)

    def test_rejects_oversized_html_page(self):
        brief = self.briefs["contractor"]
        self.write_site(brief)
        (self.root / "index.html").write_text("x" * 512001)
        with self.assertRaises(ValueError):
            evaluate_export(self.root, brief)

    def test_homepage_navigation_requires_local_links_for_each_required_page(self):
        brief = self.briefs["contractor"]
        self.write_site(brief)
        homepage = self.root / "index.html"
        homepage.write_text(homepage.read_text().replace('href="/quote/"', 'href="https://elsewhere.invalid/quote/"'))
        report = evaluate_export(self.root, brief)
        failed = [c for c in report["static_checks"] if c["check"] == "navigation-markup"]
        self.assertEqual(len(failed), 1)
        self.assertEqual(failed[0]["status"], "fail")
        self.assertIn("quote/index.html", failed[0]["evidence"])
        self.assertEqual(report["browser_functionality"], "unverified")

    def test_homepage_relative_and_root_links_pass_without_browser_claim(self):
        brief = self.briefs["cafe"]
        self.write_site(brief)
        homepage = self.root / "index.html"
        homepage.write_text(homepage.read_text().replace('href="/menu/"', 'href="menu/index.html"'))
        report = evaluate_export(self.root, brief)
        navigation = [c for c in report["static_checks"] if c["check"] == "navigation-markup"]
        self.assertEqual(navigation[0]["status"], "pass")
        self.assertEqual(report["browser_functionality"], "unverified")

    def test_malformed_generated_hrefs_do_not_crash_preflight(self):
        brief = self.briefs["contractor"]
        self.write_site(brief)
        homepage = self.root / "index.html"
        homepage.write_text(homepage.read_text().replace('href="/quote/"', 'href="https://[invalid-host/"'))
        report = evaluate_export(self.root, brief)
        failed = [c for c in report["static_checks"] if c["check"] == "navigation-markup"]
        self.assertEqual(failed[0]["status"], "fail")
        self.assertEqual(report["browser_functionality"], "unverified")

    def test_missing_local_page_link_is_reported_from_non_home_page(self):
        brief = self.briefs["contractor"]
        self.write_site(brief)
        page = self.root / "services/index.html"
        page.write_text(page.read_text().replace("</body>", '<a href="../missing/">Missing</a></body>'))
        report = evaluate_export(self.root, brief)
        failed = [c for c in report["static_checks"]
                  if c["check"] == "local-link-targets" and c["status"] == "fail"]
        self.assertEqual(len(failed), 1)
        self.assertEqual(failed[0]["page"], "services/index.html")
        self.assertIn("missing/index.html", failed[0]["evidence"])
        self.assertEqual(report["browser_functionality"], "unverified")

    def test_fragments_external_and_assets_do_not_count_as_missing_pages(self):
        brief = self.briefs["cafe"]
        self.write_site(brief)
        page = self.root / "menu/index.html"
        page.write_text(page.read_text().replace("</body>",
            '<a href="#special">Anchor</a><a href="https://outside.example/">External</a>'
            '<a href="/assets/logo.png">Image</a><a href="/">Home</a></body>'))
        report = evaluate_export(self.root, brief)
        self.assertFalse([c for c in report["static_checks"]
                          if c["check"] == "local-link-targets" and c["status"] == "fail"])

    def test_html_file_and_directory_links_resolve_against_current_page(self):
        brief = self.briefs["rv-repair"]
        self.write_site(brief)
        page = self.root / "services/index.html"
        page.write_text(page.read_text().replace("</body>",
            '<a href="../request-service/index.html">Book</a>'
            '<a href="../">Home</a></body>'))
        report = evaluate_export(self.root, brief)
        self.assertFalse([c for c in report["static_checks"]
                          if c["check"] == "local-link-targets" and c["status"] == "fail"])

    def test_form_action_rejects_missing_external_and_unsafe_target(self):
        brief = self.briefs["contractor"]
        actions_to_reject = ("", "https://forms.vendor.invalid/submit",
                             "http://benchmark.invalid/inquiry", "javascript:alert(1)",
                             "https://[bad/")
        for action in actions_to_reject:
            with self.subTest(action=action):
                self.write_site(brief)
                page = self.root / brief["form_page"]
                page.write_text(page.read_text().replace('action="/api/test-inquiry"',
                                                          'action="' + action + '"'))
                report = evaluate_export(self.root, brief)
                checks = [x for x in report["static_checks"] if x["check"] == "form-action-origin"]
                self.assertEqual(len(checks), 1)
                self.assertEqual(checks[0]["status"], "fail")
                self.assertEqual(report["form_delivery"], "unverified")

    def test_local_relative_form_action_is_source_evidence_only(self):
        brief = self.briefs["cafe"]
        self.write_site(brief)
        page = self.root / brief["form_page"]
        page.write_text(page.read_text().replace('action="/api/test-inquiry"',
                                                  'action="../api/test-inquiry"'))
        report = evaluate_export(self.root, brief)
        check = next(x for x in report["static_checks"] if x["check"] == "form-action-origin")
        self.assertEqual(check["status"], "pass")
        self.assertEqual(report["form_delivery"], "unverified")
