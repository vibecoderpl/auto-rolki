"""Slots for simultaneous film renders on one machine."""
from contextlib import ExitStack, contextmanager
import errno
import hashlib
import os
from pathlib import Path
import tempfile
import time

DOMYSLNE_RENDERY = 7


def _try_lock(file):
    file.seek(0)
    try:
        if os.name == "nt":
            import msvcrt
            msvcrt.locking(file.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(file, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError as e:
        if e.errno not in (errno.EACCES, errno.EAGAIN, errno.EDEADLK):
            raise
        return False
    return True


@contextmanager
def miejsce_renderu(rozdzial):
    try:
        limit = int(os.environ.get("FILM_RENDERY", DOMYSLNE_RENDERY))
        if limit < 1:
            raise ValueError
    except ValueError:
        raise SystemExit("FILM_RENDERY musi być dodatnią liczbą całkowitą") from None

    folder = Path(tempfile.gettempdir()) / "auto-rolki-render"
    folder.mkdir(exist_ok=True)
    key = hashlib.sha256(os.path.normcase(str(rozdzial.resolve())).encode()).hexdigest()
    with ExitStack() as files:
        local = files.enter_context((folder / f"rozdzial-{key}").open("a+b"))
        if not _try_lock(local):
            print("RENDER KOLEJKA | oczekiwanie na ten sam katalog rozdziału", flush=True)
            while not _try_lock(local):
                time.sleep(0.5)
        slots = [files.enter_context((folder / f"miejsce-{i+1}").open("a+b")) for i in range(limit)]
        czeka = False
        while True:
            for number, file in enumerate(slots, 1):
                if _try_lock(file):
                    print(f"RENDER MIEJSCE | {number}/{limit}", flush=True)
                    yield
                    return
            if not czeka:
                print(f"RENDER KOLEJKA | wszystkie miejsca zajęte ({limit})", flush=True)
                czeka = True
            time.sleep(0.5)
