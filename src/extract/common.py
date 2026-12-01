import hashlib, time, logging
from datetime import datetime, timezone
import requests
SESSION = requests.Session()
SESSION.headers['User-Agent'] = 'DSC620-T2/1.0 (academic project)'
def fetch(url, params=None):
    for attempt in range(4):
        try:
            r = SESSION.get(url, params=params, timeout=90)
            if r.status_code not in (429,500,502,503,504):
                r.raise_for_status(); return r
            delay = r.headers.get('Retry-After','')
            wait = max(2**attempt, int(delay)) if delay.isdigit() else 2**attempt
        except (requests.Timeout, requests.ConnectionError):
            if attempt == 3: raise
            wait = 2**attempt
        logging.warning('Retry %s after %s seconds', url, wait)
        time.sleep(wait)
    raise RuntimeError(f'Retries exhausted: {url}')
def save(raw, name, response, source, count, **extra):
    body = response.content
    (raw/name).write_bytes(body)
    return dict(source=source, url=response.url, retrieved_utc=datetime.now(timezone.utc).isoformat(), records=count, raw_file=name, sha256=hashlib.sha256(body).hexdigest(), **extra)
