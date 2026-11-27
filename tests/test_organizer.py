import unittest
from google_picture_organizer import capture_year, years, organize

class Fake:
    def __init__(self):
        self.created = []
        self.added = []
        self.contents = {"old": {"a"}}
    def media(self):
        return [{"id": x, "mediaMetadata": {"creationTime": date}} for x, date in
                [("a", "2025-01-01T00:00:00Z"), ("b", "2026-01-01T00:00:00Z")]]
    def albums(self):
        return {"2025": ["old"], **{y: [y] for y in self.created}}
    def members(self, album):
        return self.contents.get(album, set())
    def create(self, title):
        self.created.append(title)
        return title
    def add(self, album, ids):
        self.added.append((album, ids))
        self.contents.setdefault(album, set()).update(ids)

class Tests(unittest.TestCase):
    def test_years(self):
        self.assertEqual(list(years("2022-2026")), list(range(2022, 2027)))
        self.assertIsNone(capture_year({}))
    def test_dry_run(self):
        api = Fake()
        organize(api, None, dry=True)
        self.assertEqual(api.created, [])
        self.assertEqual(api.added, [])
    def test_create_and_rerun(self):
        api = Fake()
        organize(api, None)
        organize(api, None)
        self.assertEqual(api.created, ["2026"])
        self.assertEqual(api.added, [("2026", ["b"])])
    def test_empty_year(self):
        api = Fake()
        organize(api, years("2027"), create_only=True)
        self.assertEqual(api.created, ["2027"])
        self.assertEqual(api.added, [])
