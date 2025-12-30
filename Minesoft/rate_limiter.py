"""
Rate Limiter for Minesoft API

Implements token bucket algorithm to prevent exceeding API rate limits.
Default: 100 requests per minute (configurable).
"""

import os
import threading
import time
import logging
from typing import Optional
from functools import wraps

logger = logging.getLogger(__name__)


class RateLimitError(Exception):
    """Raised when rate limit is exceeded and retries are exhausted"""

    def __init__(self, message: str, retry_after: Optional[int] = None):
        """
        Initialize RateLimitError.

        Args:
            message: Error message
            retry_after: Seconds to wait before retrying (from Retry-After header)
        """
        super().__init__(message)
        self.retry_after = retry_after


class RateLimiter:
    """
    Token bucket rate limiter for API requests.

    Ensures we don't exceed the API's rate limit by tracking requests
    and enforcing delays when necessary.

    Example:
        limiter = RateLimiter(max_requests=100, time_window=60)
        limiter.acquire()  # Blocks until a token is available
    """

    def __init__(
        self,
        max_requests: Optional[int] = None,
        time_window: float = 60.0,
        buffer_percent: float = 0.1
    ):
        """
        Initialize rate limiter.

        Args:
            max_requests: Maximum requests allowed in time window
                         (defaults to MINESOFT_RATE_LIMIT env var or 100)
            time_window: Time window in seconds (default: 60)
            buffer_percent: Safety buffer as percentage (default: 0.1 = 10%)
        """
        # Get rate limit from env or use default
        default_limit = 100
        env_limit = os.getenv("MINESOFT_RATE_LIMIT")
        if env_limit:
            try:
                default_limit = int(env_limit)
            except ValueError:
                logger.warning(
                    f"Invalid MINESOFT_RATE_LIMIT value: {env_limit}, "
                    f"using default {default_limit}"
                )

        self.max_requests = max_requests or default_limit

        # Apply buffer to be conservative
        self.max_requests = int(self.max_requests * (1 - buffer_percent))

        self.time_window = time_window
        self.buffer_percent = buffer_percent

        # Thread-safe token tracking
        self._lock = threading.Lock()
        self._tokens = float(self.max_requests)
        self._last_update = time.time()

        logger.info(
            f"Rate limiter initialized: {self.max_requests} requests per "
            f"{self.time_window}s (buffer: {buffer_percent*100}%)"
        )

    def _refill_tokens(self) -> None:
        """Refill tokens based on elapsed time (token bucket algorithm)"""
        now = time.time()
        elapsed = now - self._last_update

        # Calculate tokens to add based on elapsed time
        # tokens_per_second = max_requests / time_window
        refill_amount = (self.max_requests / self.time_window) * elapsed

        # Add tokens but cap at max
        self._tokens = min(self.max_requests, self._tokens + refill_amount)
        self._last_update = now

    def acquire(self, tokens: int = 1, timeout: Optional[float] = None) -> bool:
        """
        Acquire token(s) for making request(s).

        Blocks until tokens are available or timeout is reached.

        Args:
            tokens: Number of tokens to acquire (default: 1)
            timeout: Maximum time to wait in seconds (None = wait forever)

        Returns:
            True if tokens acquired, False if timeout

        Raises:
            ValueError: If tokens > max_requests
        """
        if tokens > self.max_requests:
            raise ValueError(
                f"Cannot acquire {tokens} tokens, max is {self.max_requests}"
            )

        start_time = time.time()

        while True:
            with self._lock:
                self._refill_tokens()

                if self._tokens >= tokens:
                    # Consume tokens
                    self._tokens -= tokens
                    logger.debug(
                        f"Rate limiter: acquired {tokens} token(s), "
                        f"{self._tokens:.1f} remaining"
                    )
                    return True

            # Check timeout
            if timeout is not None:
                elapsed = time.time() - start_time
                if elapsed >= timeout:
                    logger.warning(
                        f"Rate limiter: timeout after {elapsed:.1f}s waiting "
                        f"for {tokens} token(s)"
                    )
                    return False

            # Calculate wait time until next token available
            with self._lock:
                if self._tokens < tokens:
                    # Time until we have enough tokens
                    tokens_needed = tokens - self._tokens
                    wait_time = (tokens_needed / self.max_requests) * self.time_window
                    # Wait for a fraction of that time before checking again
                    sleep_time = min(0.1, wait_time / 2)
                else:
                    sleep_time = 0.01

            time.sleep(sleep_time)

    def get_available_tokens(self) -> float:
        """Get current number of available tokens (for monitoring)"""
        with self._lock:
            self._refill_tokens()
            return self._tokens

    def reset(self) -> None:
        """Reset the rate limiter to full capacity"""
        with self._lock:
            self._tokens = float(self.max_requests)
            self._last_update = time.time()
            logger.info("Rate limiter reset")


def retry_with_backoff(
    max_retries: int = 5,
    initial_delay: float = 1.0,
    max_delay: float = 32.0,
    exponential_base: float = 2.0,
    jitter: bool = True
):
    """
    Decorator for retrying functions with exponential backoff.

    Retries on RateLimitError and API rate limit responses.
    Uses exponential backoff: delay = initial_delay * (base ^ retry_count)

    Args:
        max_retries: Maximum number of retry attempts (default: 5)
        initial_delay: Initial delay in seconds (default: 1.0)
        max_delay: Maximum delay in seconds (default: 32.0)
        exponential_base: Base for exponential calculation (default: 2.0)
        jitter: Add random jitter to prevent thundering herd (default: True)

    Example:
        @retry_with_backoff(max_retries=3)
        def fetch_data():
            # ... API call that might hit rate limit
            pass
    """
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            import random

            for attempt in range(max_retries + 1):
                try:
                    return func(*args, **kwargs)

                except RateLimitError as e:
                    if attempt == max_retries:
                        logger.error(
                            f"Max retries ({max_retries}) exceeded for {func.__name__}"
                        )
                        raise

                    # Use Retry-After header if available, otherwise exponential backoff
                    if hasattr(e, 'retry_after') and e.retry_after is not None:
                        delay = float(e.retry_after)
                        logger.warning(
                            f"Rate limit hit in {func.__name__}, "
                            f"retry {attempt + 1}/{max_retries} after {delay:.2f}s "
                            f"(from Retry-After header): {e}"
                        )
                    else:
                        # Calculate delay with exponential backoff
                        delay = min(
                            initial_delay * (exponential_base ** attempt),
                            max_delay
                        )

                        # Add jitter to prevent thundering herd
                        if jitter:
                            delay = delay * (0.5 + random.random())

                        logger.warning(
                            f"Rate limit hit in {func.__name__}, "
                            f"retry {attempt + 1}/{max_retries} after {delay:.2f}s: {e}"
                        )

                    time.sleep(delay)

                except Exception as e:
                    # Check if it's an API error with rate limit message
                    # Only retry if error message contains rate limit indicators
                    error_str = str(e).lower()
                    exception_name = type(e).__name__.lower()

                    # Check for rate limit indicators (must have both "rate" AND "limit" or specific phrases)
                    is_rate_limit = (
                        ("rate" in error_str and "limit" in error_str) or
                        "too many requests" in error_str or
                        "429" in error_str or
                        "ratelimit" in exception_name
                    )

                    if is_rate_limit:
                        if attempt == max_retries:
                            logger.error(
                                f"Max retries ({max_retries}) exceeded for {func.__name__}"
                            )
                            raise RateLimitError(f"Rate limit exceeded: {e}") from e

                        # Calculate delay
                        delay = min(
                            initial_delay * (exponential_base ** attempt),
                            max_delay
                        )

                        if jitter:
                            import random
                            delay = delay * (0.5 + random.random())

                        logger.warning(
                            f"Rate limit detected in {func.__name__}, "
                            f"retry {attempt + 1}/{max_retries} after {delay:.2f}s: {e}"
                        )

                        time.sleep(delay)
                    else:
                        # Not a rate limit error, re-raise immediately
                        raise

            # Should never reach here, but just in case
            raise RateLimitError(f"Retry logic failed for {func.__name__}")

        return wrapper
    return decorator


# Global rate limiter instance (singleton pattern)
_global_limiter: Optional[RateLimiter] = None
_limiter_lock = threading.Lock()


def get_global_rate_limiter(
    max_requests: Optional[int] = None,
    time_window: float = 60.0
) -> RateLimiter:
    """
    Get or create the global rate limiter instance.

    Args:
        max_requests: Max requests (only used on first call)
        time_window: Time window in seconds (only used on first call)

    Returns:
        Global RateLimiter instance
    """
    global _global_limiter

    if _global_limiter is None:
        with _limiter_lock:
            # Double-check pattern
            if _global_limiter is None:
                _global_limiter = RateLimiter(
                    max_requests=max_requests,
                    time_window=time_window
                )

    return _global_limiter
