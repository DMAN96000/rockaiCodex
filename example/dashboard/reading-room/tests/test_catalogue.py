import unittest

from reading_room.catalogue import Book, search_authors, search_titles

BOOKS = [Book("The Quiet Harbour", ["Ada Moss"]), Book("Night Garden", ["Zoë Park", "Ada Moss"])]


class SearchTest(unittest.TestCase):
    def test_titles_ignore_case(self):
        self.assertEqual([b.title for b in search_titles(BOOKS, "harbour")], ["The Quiet Harbour"])

    def test_authors_match_any_author(self):
        self.assertEqual(len(search_authors(BOOKS, "ada")), 2)
