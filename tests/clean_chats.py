"""For tests that open one chat after another with the same request and mean each as a start of its own.

There the offer to continue an unfinished change is right, and in the way. tests/test_fewer_stops.py and
tests/test_stalled_review.py test the offer itself.
"""
from unittest.mock import patch


def without_offers(test):
    quiet = patch("rockflow.conversation.unfinished.find", return_value=[])
    quiet.start()
    test.addCleanup(quiet.stop)
