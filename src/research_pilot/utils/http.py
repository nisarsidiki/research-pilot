import time, random, requests
from email.utils import parsedate_to_datetime
from datetime import datetime, timezone

def http_get(url, params=None, headers=None,
             retries=5, backoff=2.0, timeout=30):

    if retries < 1:
        raise ValueError("retries must be at least 1")

    retry_codes = {429, 500, 502, 503, 504}

    for attempt in range(retries):

        wait = backoff ** attempt

        try:
            response = requests.get(
                url,
                params=params,
                headers=headers,
                timeout=timeout
            )

            if response.status_code not in retry_codes:
                response.raise_for_status()
                return response

            if attempt == retries - 1:
                response.raise_for_status()

            retry_after = response.headers.get("Retry-After")

            if retry_after:
                try:
                    wait = max(0, float(retry_after))
                except ValueError:
                    try:
                        retry_date = parsedate_to_datetime(
                            retry_after
                        )
                        wait = max(
                            0,
                            (retry_date - datetime.now(
                                timezone.utc
                            )).total_seconds()
                        )
                    except (ValueError, TypeError, OverflowError):
                        pass

            response.close()

        except (
            requests.exceptions.ConnectionError,
            requests.exceptions.Timeout
        ):
            if attempt == retries - 1:
                raise

        time.sleep(wait + random.uniform(0, 1))
