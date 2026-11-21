"""Helpers puros para disponibilidade semanal. Sem imports do Django, então rodam (e testam) sem banco de dados."""

from dataclasses import dataclass
from datetime import time


@dataclass(frozen=True)
class Slot:
    weekday: int  # 0 = segunda ... 6 = domingo, como datetime.weekday()
    start: time
    end: time

    @property
    def minutes(self):
        return (self.end.hour * 60 + self.end.minute) - (self.start.hour * 60 + self.start.minute)


def _by_day(slots):
    days = {}
    for slot in slots:
        days.setdefault(slot.weekday, []).append(slot)
    return {day: sorted(items, key=lambda s: (s.start, s.end)) for day, items in days.items()}


def find_overlaps(slots):
    """Retorna pares de intervalos que compartilham horário no mesmo dia da semana. Intervalos que se tocam não se sobrepõem."""
    pairs = []
    for items in _by_day(slots).values():
        for index, current in enumerate(items):
            for other in items[index + 1:]:
                if other.start >= current.end:
                    break
                pairs.append((current, other))
    return pairs


def merge_slots(slots):
    """Mescla intervalos sobrepostos ou adjacentes por dia da semana; o planejador deve sempre partir disto."""
    merged = []
    for day, items in sorted(_by_day(slots).items()):
        current = items[0]
        for slot in items[1:]:
            if slot.start <= current.end:
                current = Slot(day, current.start, max(current.end, slot.end))
            else:
                merged.append(current)
                current = slot
        merged.append(current)
    return merged


def weekly_minutes(slots):
    return sum(slot.minutes for slot in merge_slots(slots))
