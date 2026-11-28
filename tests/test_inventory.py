import unittest
from app.inventory import inventory

class InventoryTests(unittest.TestCase):
    def test_extracts_functional_elements(self):
        html = '<title>Shop</title><h1>Welcome</h1><a href="/book">Book</a><form method="post" action="/send"><input name="email" required></form>'
        result = inventory(html, "https://example.com/")
        self.assertEqual(result["title"], "Shop")
        self.assertEqual(result["internal_links"], ["https://example.com/book"])
        self.assertEqual(result["forms"][0]["method"], "POST")
        self.assertTrue(result["forms"][0]["fields"][0]["required"])
    def test_malformed_source_urls_are_ignored_without_crashing(self):
        html = ('<a href="https://[invalid-host/">Bad</a>'
                '<a href="/contact/">Good</a>'
                '<img src="https://[invalid-host/" alt="Untrusted">'
                '<form action="https://[invalid-host/"><input name="email"></form>')
        report = inventory(html, "https://example.com/")
        self.assertEqual(report["internal_links"], ["https://example.com/contact/"])
        self.assertEqual(report["external_links"], [])
        self.assertEqual(report["images"][0]["src"], "")
        self.assertEqual(report["forms"][0]["action"], "")

    def test_rejects_invalid_base_url(self):
        with self.assertRaises(ValueError):
            inventory("<h1>Hello</h1>", "file:///tmp/demo.html")
    def test_does_not_include_javascript_links(self):
        result = inventory('<a href="javascript:alert(1)">Click</a>', "https://example.com")
        self.assertEqual(result["internal_links"], [])

if __name__ == "__main__":
    unittest.main()
