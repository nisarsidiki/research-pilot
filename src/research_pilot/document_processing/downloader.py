from pathlib import Path
import requests, time, random
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime

MAX_PDF_BYTES = 50 * 1024 * 1024
RETRY_CODES = {429, 500, 502, 503, 504}


def retry_delay(value, attempt):
    try:
        delay = float(value)
    except (TypeError, ValueError):
        try:
            date = parsedate_to_datetime(value)
            delay = (date - datetime.now(timezone.utc)).total_seconds()
        except (TypeError, ValueError, OverflowError):
            delay = 2 ** attempt + random.uniform(0, 1)
    return max(0, delay)


def download_pdf(url, destination, retries=3,
                 max_bytes=MAX_PDF_BYTES):
    destination = Path(destination)
    if retries < 1 or max_bytes < 1:
        raise ValueError("Invalid download limits")
    for attempt in range(retries):
        try:
            with requests.get(url, stream=True,
                              timeout=(10, 30)) as response:
                response.raise_for_status()
                total = 0
                with destination.open("wb") as f:
                    for chunk in response.iter_content(65536):
                        total += len(chunk)
                        if total > max_bytes:
                            raise ValueError("PDF exceeds size limit")
                        f.write(chunk)
                if total == 0:
                    raise ValueError("Empty response")
                return total
        except (requests.ConnectionError, requests.Timeout,
                requests.exceptions.ChunkedEncodingError,
                requests.HTTPError) as exc:
            destination.unlink(missing_ok=True)
            r = getattr(exc, "response", None)
            if isinstance(exc, requests.HTTPError):
                if r is None or r.status_code not in RETRY_CODES:
                    raise
            if attempt == retries - 1:
                raise
            delay = retry_delay(
                r.headers.get("Retry-After") if r is not None else None,
                attempt)
            if delay > 60:
                raise RuntimeError("Retry deferred by server") from exc
            time.sleep(delay)
        except Exception:
            destination.unlink(missing_ok=True)
            raise
