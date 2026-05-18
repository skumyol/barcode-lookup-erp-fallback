import time
from contextlib import contextmanager


@contextmanager
def track_latency(name: str):
    t0 = time.monotonic()
    yield
    elapsed = int((time.monotonic() - t0) * 1000)
