"""Polite OpenAlex client: exponential backoff, request + rate-limit logging, gzip raw caching (V2)."""
import gzip, hashlib, json, os, time, datetime as dt
import requests

MAILTO = "milesmiaosx@mail.grokbot.com"
BASE = "https://api.openalex.org"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, "data", "raw")
LOG = os.path.join(RAW, "request_log.jsonl")
os.makedirs(RAW, exist_ok=True)
S = requests.Session()
S.headers.update({"User-Agent": f"v2-study-llm-prose (mailto:{MAILTO})", "From": MAILTO})


def utcnow():
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


def get(path, params, cache_name=None, max_tries=8, base=BASE):
    params = dict(params)
    if base == BASE:
        params["mailto"] = MAILTO
    if cache_name:
        fp = os.path.join(RAW, cache_name + ".json.gz")
        os.makedirs(os.path.dirname(fp), exist_ok=True)
        if os.path.exists(fp):
            with gzip.open(fp, "rt") as f:
                return json.load(f)["response"]
    delay = 2.0
    for attempt in range(max_tries):
        t0 = utcnow()
        try:
            r = S.get(base + path, params=params, timeout=120)
        except requests.RequestException as e:
            print("net error", e, flush=True); time.sleep(delay); delay *= 2; continue
        rec = {"ts_utc": t0, "path": path, "params": params, "status": r.status_code,
               "credits_used": r.headers.get("x-ratelimit-credits-used"),
               "credits_remaining": r.headers.get("x-ratelimit-remaining"),
               "reset_s": r.headers.get("x-ratelimit-reset"), "cached": False}
        with open(LOG, "a") as f:
            f.write(json.dumps(rec) + "\n")
        if r.status_code == 200:
            data = r.json()
            if cache_name:
                with gzip.open(fp, "wt") as f:
                    json.dump({"query_ts_utc": t0, "url": r.url, "response": data,
                               "ratelimit_remaining": rec["credits_remaining"]}, f)
            return data
        if r.status_code in (429, 500, 502, 503, 504):
            if r.status_code == 429 and rec["credits_remaining"] == "0":
                raise RuntimeError("Daily credit budget exhausted: " + r.text[:300])
            ra = r.headers.get("Retry-After")
            wait = float(ra) if ra and ra.replace('.', '', 1).isdigit() and float(ra) < 120 else delay
            print(f"HTTP {r.status_code}; backoff {wait}s; remaining={rec['credits_remaining']}", flush=True)
            time.sleep(wait); delay = min(delay * 2, 120); continue
        raise RuntimeError(f"HTTP {r.status_code}: {r.text[:500]}")
    raise RuntimeError("max retries exceeded")


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()
