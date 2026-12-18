import math


def cos(a, b):
    na = math.sqrt(sum(x * x for x in a)) or 1.0
    nb = math.sqrt(sum(x * x for x in b)) or 1.0
    return sum(x * y for x, y in zip(a, b)) / (na * nb)


class VectorMemory:
    def __init__(self):
        self.items: list[tuple[list[float], str]] = []

    def add(self, vec, text):
        self.items.append((vec, text))

    def recall(self, vec, k=3):
        return [t for _, t in sorted(self.items, key=lambda it: -cos(vec, it[0]))[:k]]
