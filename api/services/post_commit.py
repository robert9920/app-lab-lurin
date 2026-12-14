"""Work that must only happen once the request transaction has committed."""

import logging
from contextvars import ContextVar

_pending = ContextVar("post_commit_pending", default=None)


def after_commit(callback):
    """Queue callback for the current request; without a request scope it runs immediately."""
    pending = _pending.get()
    if pending is None:
        _run(callback)
    else:
        pending.append(callback)


def begin():
    return _pending.set([])


def finish(token, committed):
    pending = _pending.get() or []
    _pending.reset(token)
    if committed:
        for callback in pending:
            _run(callback)


def _run(callback):
    try:
        callback()
    except Exception as error:
        # Cleanup is best effort; never log storage keys or file contents.
        logging.getLogger(__name__).warning("Post-commit cleanup failed: %s", type(error).__name__)
