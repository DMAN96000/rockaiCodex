"""Catalogue records and lookups."""


class Book:
    def __init__(self, title, authors):
        self.title = title
        self.authors = authors


def search_titles(books, text):
    needle = text.strip().lower()
    return [book for book in books if needle in book.title.lower()]


def search_authors(books, text):
    needle = text.strip().lower()
    return [book for book in books if any(needle in author.lower() for author in book.authors)]
