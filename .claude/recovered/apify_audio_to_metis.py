import json, time, subprocess, sys, os

SCRATCH = "/private/tmp/claude-501/-Users-vvorski-dev-METIS-pub/2e1ae802-bc1e-4b98-bd12-7967f1c4dfcc/scratchpad"
APIFY_TOKEN = os.environ["APIFY_TOKEN"]  # was hardcoded here; rotate the old value
ACTOR_ID = "UUhJDfKJT2SsXdclR"
METIS_URL = "https://app.the-gathering.earth"

with open(f"{SCRATCH}/metis_login.json") as f:
    METIS_TOKEN = json.load(f)["token"]

import urllib.request

def http(method, url, headers=None, data=None, is_json=True):
    headers = headers or {}
    body = None
    if data is not None:
        body = json.dumps(data).encode() if is_json else data
        if is_json:
            headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=body, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req) as resp:
            return resp.status, resp.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()

# conv_id -> youtube url, already launched run ids from prior manual step
conv_urls = {
    "89": "https://www.youtube.com/watch?v=51QKWNyCM_g",
    "90": "https://www.youtube.com/watch?v=gW2TmlGscQ4",
    "91": "https://www.youtube.com/watch?v=X8f7lGMCn6o",
    "92": "https://www.youtube.com/watch?v=J8RC5gfGJYQ",
    "93": "https://www.youtube.com/watch?v=EdvtmdEP_PQ",
    "94": "https://www.youtube.com/watch?v=APdKtnmy-5s",
    "95": "https://www.youtube.com/watch?v=_COO_o5TSyE",
    "96": "https://www.youtube.com/watch?v=9jGGh8kMmCM",
    "97": "https://www.youtube.com/watch?v=E89tbdZgb0o",
    "98": "https://www.youtube.com/watch?v=bPWjko-GTSk",
}

already_launched = {}

MAX_CONCURRENT = 4
STATUS = {}  # conv_id -> dict(state, run_id, error)
LOG = f"{SCRATCH}/orchestrate_log.jsonl"

def log(msg):
    with open(LOG, "a") as f:
        f.write(json.dumps({"t": time.time(), "msg": msg}) + "\n")
    print(msg, flush=True)

def launch_run(conv_id, url):
    body = {
        "preferredFormat": "mp3",
        "preferredQuality": "360p",
        "storeInKVStore": False,
        "videos": [{"url": url}],
        "filenameTemplateParts": ["title"],
    }
    status, resp = http("POST", f"https://api.apify.com/v2/acts/{ACTOR_ID}/runs?token={APIFY_TOKEN}", data=body)
    d = json.loads(resp)
    if status not in (200, 201):
        log(f"conv {conv_id}: launch FAILED status={status} resp={d}")
        return None
    run_id = d["data"]["id"]
    log(f"conv {conv_id}: launched run {run_id}")
    return run_id

def get_run_status(run_id):
    status, resp = http("GET", f"https://api.apify.com/v2/actor-runs/{run_id}?token={APIFY_TOKEN}")
    d = json.loads(resp)
    return d["data"]

def download_and_upload(conv_id, run_data):
    dataset_id = run_data["defaultDatasetId"]
    status, resp = http("GET", f"https://api.apify.com/v2/datasets/{dataset_id}/items?token={APIFY_TOKEN}")
    items = json.loads(resp)
    if not items:
        log(f"conv {conv_id}: no dataset items, skipping upload")
        return False
    item = items[0]
    file_url = item.get("downloadedFileUrl")
    if not file_url:
        log(f"conv {conv_id}: no downloadedFileUrl in dataset item, skipping")
        return False
    if "?" in file_url:
        file_url += f"&token={APIFY_TOKEN}"
    else:
        file_url += f"?token={APIFY_TOKEN}"

    local_path = f"{SCRATCH}/audio_{conv_id}.mp3"
    subprocess.run(["curl", "-s", "-L", "-o", local_path, file_url], check=True)
    size = os.path.getsize(local_path)
    log(f"conv {conv_id}: downloaded {size} bytes to {local_path}")

    # upload to METIS via multipart curl (simpler than building multipart in urllib)
    upload_result_path = f"{SCRATCH}/metis_upload_{conv_id}.json"
    r = subprocess.run([
        "curl", "-s", "-o", upload_result_path, "-w", "%{http_code}",
        "-X", "POST", f"{METIS_URL}/api/coherence/conversations/{conv_id}/audio",
        "-H", f"Authorization: Bearer {METIS_TOKEN}",
        "-F", f"audio=@{local_path};type=audio/mpeg",
    ], capture_output=True, text=True)
    http_code = r.stdout.strip()
    log(f"conv {conv_id}: METIS upload status={http_code}")
    if http_code == "201":
        os.remove(local_path)
        return True
    else:
        with open(upload_result_path) as f:
            log(f"conv {conv_id}: METIS upload error body: {f.read()[:500]}")
        return False

def main():
    pending = [c for c in conv_urls if c not in already_launched]
    active = {}  # conv_id -> run_id
    for conv_id, run_id in already_launched.items():
        active[conv_id] = run_id
        STATUS[conv_id] = {"state": "running", "run_id": run_id}

    done = {}
    failed = {}

    while active or pending:
        # launch more if slots free
        while pending and len(active) < MAX_CONCURRENT:
            conv_id = pending.pop(0)
            run_id = launch_run(conv_id, conv_urls[conv_id])
            if run_id:
                active[conv_id] = run_id
                STATUS[conv_id] = {"state": "running", "run_id": run_id}
            else:
                failed[conv_id] = "launch_failed"
                STATUS[conv_id] = {"state": "failed", "error": "launch_failed"}

        if not active:
            break

        time.sleep(20)

        for conv_id in list(active.keys()):
            run_id = active[conv_id]
            run_data = get_run_status(run_id)
            st = run_data["status"]
            if st == "SUCCEEDED":
                log(f"conv {conv_id}: run SUCCEEDED, downloading + uploading")
                ok = download_and_upload(conv_id, run_data)
                if ok:
                    done[conv_id] = run_id
                    STATUS[conv_id] = {"state": "done", "run_id": run_id}
                else:
                    failed[conv_id] = "upload_failed"
                    STATUS[conv_id] = {"state": "failed", "error": "upload_failed", "run_id": run_id}
                del active[conv_id]
            elif st in ("FAILED", "ABORTED", "TIMED-OUT"):
                log(f"conv {conv_id}: run {st}")
                failed[conv_id] = st
                STATUS[conv_id] = {"state": "failed", "error": st, "run_id": run_id}
                del active[conv_id]
            # else still running/ready, keep polling

    with open(f"{SCRATCH}/orchestrate_result.json", "w") as f:
        json.dump({"done": done, "failed": failed}, f, indent=2)
    log(f"FINISHED. done={list(done.keys())} failed={failed}")

if __name__ == "__main__":
    main()
