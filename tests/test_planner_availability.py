import unittest
from datetime import time

from apps.planner.availability import Slot, find_overlaps, merge_slots, weekly_minutes


def slot(day, start, end):
    return Slot(day, time(*start), time(*end))


class AvailabilityHelpersTests(unittest.TestCase):
    def test_overlap_on_same_day_is_found(self):
        a, b = slot(0, (19, 0), (21, 0)), slot(0, (20, 0), (22, 0))
        self.assertEqual(find_overlaps([b, a]), [(a, b)])

    def test_touching_or_different_day_slots_do_not_overlap(self):
        slots = [slot(0, (8, 0), (10, 0)), slot(0, (10, 0), (12, 0)), slot(1, (8, 0), (10, 0))]
        self.assertEqual(find_overlaps(slots), [])

    def test_merge_joins_overlapping_and_touching_slots_per_day(self):
        merged = merge_slots([
            slot(0, (19, 0), (21, 0)), slot(0, (20, 0), (22, 0)), slot(0, (8, 0), (9, 0)),
            slot(0, (9, 0), (10, 0)), slot(2, (8, 0), (9, 0)),
        ])
        self.assertEqual(merged, [slot(0, (8, 0), (10, 0)), slot(0, (19, 0), (22, 0)), slot(2, (8, 0), (9, 0))])

    def test_weekly_minutes_counts_overlapping_time_once(self):
        self.assertEqual(weekly_minutes([slot(0, (19, 0), (21, 0)), slot(0, (20, 0), (22, 0))]), 180)

    def test_empty_input(self):
        self.assertEqual((find_overlaps([]), merge_slots([]), weekly_minutes([])), ([], [], 0))
