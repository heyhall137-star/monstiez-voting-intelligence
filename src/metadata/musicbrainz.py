
import hashlib
import json
import random
import threading
import time

from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path

import httpx


PROJECT_ROOT = Path(__file__).resolve().parents[2]

CACHE_FILE = (
    PROJECT_ROOT
    / "data"
    / "processed"
    / "metadata_cache"
    / "musicbrainz.json"
)

BASE_URL = "https://musicbrainz.org/ws/2"

RETRYABLE_STATUS_CODES = {
    429, 500, 502, 503, 504
}


class MusicBrainzError(Exception):
    """Base exception for MusicBrainz client errors."""


class MusicBrainzUnavailable(MusicBrainzError):
    """Raised when MusicBrainz remains unavailable after retries."""


class MusicBrainzClient:

    # Shared between client instances in this Python process.
    _request_lock = threading.Lock()
    _last_request_time = 0.0

    def __init__(
        self,
        user_agent=None,
        requests_per_second=1.0,
        max_retries=4,
        base_backoff=2.0,
        max_backoff=60.0,
        cache_file=CACHE_FILE,
    ):
        if requests_per_second <= 0:
            raise ValueError("requests_per_second must be positive")

        self.max_retries = max_retries
        self.base_backoff = base_backoff
        self.max_backoff = max_backoff

        self.minimum_interval = 1.0 / requests_per_second

        self.cache_file = Path(cache_file)
        self.cache_file.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        self.headers = {
            "User-Agent": user_agent or (
                "MonstiezVotingIntelligence/0.1 "
                "(https://github.com/heyhall137-star/"
                "monstiez-voting-intelligence)"
            ),
            "Accept": "application/json",
        }

        self.http = httpx.Client(
            headers=self.headers,
            timeout=30,
            follow_redirects=True,
        )

        self._cache_lock = threading.Lock()
        self._cache = self._load_cache()

    def _load_cache(self):
        if not self.cache_file.exists():
            return {}

        try:
            with self.cache_file.open(
                "r",
                encoding="utf-8"
            ) as file:
                data = json.load(file)

            return data if isinstance(data, dict) else {}

        except (OSError, json.JSONDecodeError):
            return {}

    def _save_cache(self):
        temporary_file = self.cache_file.with_suffix(".tmp")

        with temporary_file.open(
            "w",
            encoding="utf-8"
        ) as file:
            json.dump(
                self._cache,
                file,
                ensure_ascii=False,
                indent=2
            )

        temporary_file.replace(self.cache_file)

    def _cache_key(self, method, path, params):
        payload = json.dumps(
            {
                "method": method.upper(),
                "path": path,
                "params": params or {},
            },
            sort_keys=True,
            ensure_ascii=False,
        )

        return hashlib.sha256(
            payload.encode("utf-8")
        ).hexdigest()

    def _get_cached(self, key):
        with self._cache_lock:
            return self._cache.get(key)

    def _store_cache(self, key, value):
        with self._cache_lock:
            self._cache[key] = {
                "cached_at": datetime.now(
                    timezone.utc
                ).isoformat(),
                "data": value,
            }

            self._save_cache()

    def _wait_for_rate_limit(self):
        with self._request_lock:
            elapsed = (
                time.monotonic()
                - self._last_request_time
            )

            wait_time = self.minimum_interval - elapsed

            if wait_time > 0:
                time.sleep(wait_time)

            self.__class__._last_request_time = (
                time.monotonic()
            )

    @staticmethod
    def _retry_after_seconds(response):
        value = response.headers.get("Retry-After")

        if not value:
            return None

        try:
            return max(0.0, float(value))
        except ValueError:
            pass

        try:
            retry_date = parsedate_to_datetime(value)

            if retry_date.tzinfo is None:
                retry_date = retry_date.replace(
                    tzinfo=timezone.utc
                )

            return max(
                0.0,
                (
                    retry_date
                    - datetime.now(timezone.utc)
                ).total_seconds()
            )

        except (TypeError, ValueError, OverflowError):
            return None

    def request(self, method, path, params=None):
        method = method.upper()

        if method != "GET":
            raise ValueError(
                "This client currently supports GET requests only"
            )

        cache_key = self._cache_key(
            method,
            path,
            params
        )

        cached = self._get_cached(cache_key)

        if cached is not None:
            return cached["data"]

        url = f"{BASE_URL}/{path.lstrip('/')}"

        for attempt in range(self.max_retries + 1):
            self._wait_for_rate_limit()

            try:
                response = self.http.request(
                    method,
                    url,
                    params=params,
                )

            except httpx.RequestError as error:
                if attempt >= self.max_retries:
                    raise MusicBrainzUnavailable(
                        f"Network request failed: {error}"
                    ) from error

                delay = min(
                    self.max_backoff,
                    self.base_backoff * (2 ** attempt)
                )

                delay += random.uniform(0, delay * 0.25)

                print(
                    f"Network error. "
                    f"Retrying in {delay:.1f} seconds..."
                )

                time.sleep(delay)
                continue

            if response.status_code in RETRYABLE_STATUS_CODES:
                if attempt >= self.max_retries:
                    raise MusicBrainzUnavailable(
                        "MusicBrainz remained unavailable. "
                        f"Last HTTP status: {response.status_code}"
                    )

                retry_after = self._retry_after_seconds(
                    response
                )

                exponential_delay = min(
                    self.max_backoff,
                    self.base_backoff * (2 ** attempt)
                )

                delay = (
                    retry_after
                    if retry_after is not None
                    else exponential_delay
                )

                jitter = random.uniform(
                    0,
                    min(5.0, delay * 0.25)
                )

                delay += jitter

                print(
                    f"HTTP {response.status_code}. "
                    f"Retry {attempt + 1}/{self.max_retries}. "
                    f"Waiting {delay:.2f} seconds."
                )
                print(
                    f"HTTP {response.status_code}. "
                    f"Retrying in {delay:.1f} seconds..."
                )

                time.sleep(delay)
                continue

            response.raise_for_status()

            data = response.json()

            # Cache only successful responses.
            self._store_cache(cache_key, data)

            return data

        raise MusicBrainzUnavailable(
            "MusicBrainz request failed after retries"
        )


    @staticmethod
    def _escape_query_phrase(value):
        """Escape characters that could break a quoted MusicBrainz query."""
        return str(value).replace("\\", "\\\\").replace('"', '\\"')

    def search_recordings(self, query, limit=5):
        return self.request(
            "GET",
            "recording",
            params={
                "query": query,
                "fmt": "json",
                "limit": limit,
            },
        )

    def search_recordings_by_artist_title(
        self,
        artist,
        title,
        limit=5,
    ):
        """Search recordings using both artist and title."""
        if not artist or not title:
            raise ValueError("Both artist and title are required.")

        escaped_artist = self._escape_query_phrase(artist)
        escaped_title = self._escape_query_phrase(title)

        query = (
            f'recording:"{escaped_title}" '
            f'AND artist:"{escaped_artist}"'
        )

        return self.search_recordings(query, limit=limit)

    def get_recording(self, recording_id):
        return self.request(
            "GET",
            f"recording/{recording_id}",
            params={
                "fmt": "json",
                "inc": "artists+releases+aliases",
            },
        )

    def search_artists(self, query, limit=5):
        """Search MusicBrainz artists using a general query."""
        return self.request(
            "GET",
            "artist",
            params={
                "query": query,
                "fmt": "json",
                "limit": limit,
            },
        )

    def close(self):
        self.http.close()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        self.close()
