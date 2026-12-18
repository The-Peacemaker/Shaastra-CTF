import random, time


def retry(fn, tries=5, base=0.5, cap=30.0):
    for i in range(tries):
        try:
            return fn()
        except Exception:
            if i == tries - 1:
                raise
            time.sleep(min(cap, base * 2 ** i) * (0.5 + random.random() / 2))
