import os
import sys
from contextlib import contextmanager

@contextmanager
def ignore_stderr():
    """Redirige stderr a /dev/null para ignorar warnings de ALSA/JACK."""
    devnull = os.open(os.devnull, os.O_WRONLY)
    old_stderr = os.dup(sys.stderr.fileno())
    os.dup2(devnull, sys.stderr.fileno())
    try:
        yield
    finally:
        os.dup2(old_stderr, sys.stderr.fileno())
        os.close(devnull)