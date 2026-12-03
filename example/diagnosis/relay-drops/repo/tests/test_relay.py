import unittest

from relay.relay import Relay


class RelayTests(unittest.TestCase):
    def test_one_sensor_is_archived_in_order(self):
        archive = []
        relay = Relay(archive)
        for seq in (1, 2, 3):
            self.assertEqual(relay.accept("A1", seq, 20.5), "buffered")
        relay.flush()
        self.assertEqual([reading[:2] for reading in archive], [("A1", 1), ("A1", 2), ("A1", 3)])

    def test_a_repeated_reading_is_skipped(self):
        relay = Relay([])
        relay.accept("A1", 1, 20.5)
        self.assertEqual(relay.accept("A1", 1, 20.5), "duplicate")


if __name__ == "__main__":
    unittest.main()
