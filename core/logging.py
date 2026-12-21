import sys
import time
import functools
import logging

logger =  logging.getLogger(__name__)


def init_logging(
        level: int = logging.INFO,
        log_file: str | None = None,
) -> None:
    """Configure application logging.

    Args:
        level: Minimum logging severity.
        log_file: Optional path to a UTF-8 log file.
            If omitted, messages are logged to standard output.

    Notes:
        Existing root logger configuration may prevent
        logging.basicConfig from applying these settings.
    """
    handlers: list[logging.Handler] = [logging.StreamHandler(sys.stdout)]
    if log_file:
        handlers.append(logging.FileHandler(log_file, encoding="utf-8"))
    logging.basicConfig(
        level=level,
        format="%(asctime)s | %(levelname)-7s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
        handlers=handlers
    )
    logging.getLogger("httpcore2").setLevel(logging.WARNING)



def time_logging(message: str | None = None):
    """Create a decorator that logs synchronous function execution time.

    Args:
        message: Optional description used in the log message.
            Defaults to the decorated function's name.

    Returns:
        A decorator that logs the duration of successful
        function calls and preserves their return values.
    """
    def decorator(func):
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            start = time.perf_counter()
            result = func(*args, **kwargs)
            elapsed  = time.perf_counter() - start
            if message:
                desc = message
            else:
                desc = f"{func.__name__}"

            logger.info(f"{desc} finished in {elapsed:.2f} seconds.")
            return result

        return wrapper
    return decorator