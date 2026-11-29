#!/usr/bin/env python3
"""Agent-assisted organization import: prompt, Markdown review, inspect, apply."""

import argparse
import hashlib
import json
import re
import sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urlencode, urlsplit
from urllib.request import Request, build_opener

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))
import metis_api as api

START, END = "<!-- profile:start -->", "<!-- profile:end -->"


def web_url(value):
    if not isinstance(value, str):
        raise ValueError("URLs must be strings.")
    parts = urlsplit(value)
    if parts.scheme not in ("https", "http") or not parts.hostname or parts.username or parts.password:
        raise ValueError("Use a public http(s) URL without credentials.")
    return value


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def scaffold(source, path):
    """Create one review artifact; never overwrite an existing draft."""
    import yaml
    web_url(source)
    meta = {"status": "draft", "name": "", "source": source,
            "website": "", "linkedin": "", "org_id": None, "logo": "",
            "candidate_people": []}
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf-8") as output:
        output.write("---\n" + yaml.safe_dump(meta, sort_keys=False) + "---\n\n")
        output.write(f"{START}\n\n{END}\n\n## Editorial review (not published)\n\n")
        output.write("### Sources and access dates\n\n### People and roles\n\n")
        output.write("### Proposed METIS changes\n\n### Unresolved questions\n")


def prompt(source, path):
    web_url(source)
    scaffold(source, path)
    guide = Path(__file__).with_name("README.md").read_text(encoding="utf-8")
    synthesis = guide.split("## Synthesis prompt\n", 1)[1].split("\n## ", 1)[0]
    return (f"Use $organisation-profile to research {source}.\n"
            f"Read automation/metis/organisation-profile/README.md, including Browser research in each client.\n"
            f"Fill the review file at {path.resolve()}. Only the text between {START} and {END} is published.\n"
            "Use the current client's live Chrome connector for LinkedIn; never HTTP or web search.\n"
            "Find relevant people and check METIS matches; retain sourced roles and identity links.\n"
            "Show the completed Markdown file FIRST. Then present the people candidates and ask which to add/link,\n"
            "with proposed journeys/steps and whether they grant access or public visibility.\n"
            "Do not create memberships merely because someone is named on a website.\n"
            "Set status: ready once the researched draft is complete. Run inspect and show the proposed changes.\n"
            "Wait for any requested approval before apply. Drafting does not authorize a live import.\n\n"
            + synthesis.strip())


def load_draft(path):
    import yaml
    import markdown
    raw = path.read_text(encoding="utf-8")
    sections = re.split(r"^---\s*$", raw, maxsplit=2, flags=re.M)
    if len(sections) != 3 or sections[0].strip():
        raise ValueError("The draft must start with YAML frontmatter.")
    try:
        meta = yaml.safe_load(sections[1])
    except yaml.YAMLError as error:
        raise ValueError("Invalid YAML frontmatter; correct the review file.") from error
    if not isinstance(meta, dict) or meta.get("status") != "ready":
        raise ValueError("Finish the draft and set status: ready before inspect/apply.")
    if not isinstance(meta.get("name"), str) or not meta["name"].strip():
        raise ValueError("A researched organization name is required.")
    body = sections[2]
    if body.count(START) != 1 or body.count(END) != 1 or body.index(START) > body.index(END):
        raise ValueError("Exactly one ordered profile marker pair is required.")
    public = body.split(START, 1)[1].split(END, 1)[0].strip()
    if not public:
        raise ValueError("The public profile is empty.")
    # Rich text comes from Markdown, not executable/raw HTML supplied by a site.
    if re.search(r"</?[A-Za-z][\w-]*(?:\s[^>]*|/?)>", public):
        raise ValueError("Use Markdown rather than raw HTML in the public profile.")
    links = {k: web_url(meta[k]) for k in ("source", "website", "linkedin") if meta.get(k)}
    if not links.get("source"):
        raise ValueError("A source URL is required.")
    if meta.get("org_id") is not None and (type(meta["org_id"]) is not int or meta["org_id"] <= 0):
        raise ValueError("org_id must be a positive METIS ID or null.")
    people = meta.get("candidate_people", [])
    if not isinstance(people, list):
        raise ValueError("candidate_people must be a list.")
    for person in people:
        if not isinstance(person, dict) or not all(isinstance(person.get(k), str) and person[k].strip() for k in ("name", "role", "source")):
            raise ValueError("Each candidate needs name, precise role and source.")
        web_url(person["source"])
        if person.get("linkedin"):
            web_url(person["linkedin"])
    logo = (path.parent / meta["logo"]).resolve() if meta.get("logo") else None
    if logo:
        logo_bytes(logo)  # Validate before any write.
    return {"meta": meta, "html": markdown.markdown(public), "links": links,
            "logo": logo, "sha256": digest(path)}


def pages(call, endpoint, **params):
    offset = 0
    while True:
        result = call(endpoint + "?" + urlencode({**params, "limit": 100, "offset": offset}))
        yield from result.get("items", [])
        if not result.get("has_more"):
            return
        if not result.get("items"):
            raise ValueError("Pagination reported more results but returned an empty page.")
        offset += 100


def _same_name(a, b):
    """True when one name contains the other as whole words, ignoring case: "NION" matches
    "NION Berlin" but not "Gaia Alliance" or "Communion", which the fuzzy name search returns."""
    a, b = a.casefold().strip(), b.casefold().strip()
    if not a or not b:
        return False
    return any(re.search(rf"(?<!\w){re.escape(x)}(?!\w)", y) for x, y in ((a, b), (b, a)))


def org_matches(draft, call):
    found = {}
    name = draft["meta"]["name"]
    for item in pages(call, "/holons", q=name, **{"class": "organisation"}):
        if _same_name(name, item.get("name") or ""):
            found[item["id"]] = item
    for value in dict.fromkeys(draft["links"].values()):
        for item in pages(call, "/holons", link=value):
            found[item["id"]] = item
    return list(found.values())


def inspect(draft, call):
    people = []
    for person in draft["meta"].get("candidate_people", []):
        matches = list(pages(call, "/people", q=person["name"]))
        people.append({**person, "existing_candidates": [
            {k: item.get(k) for k in ("id", "name", "contact")} for item in matches],
            "decision": "Ask which person to reuse/create and whether to link; names alone are not identity."})
    return {"sha256": draft["sha256"], "org_id": draft["meta"].get("org_id"),
            "organization_candidates": [{k: item.get(k) for k in ("id", "name", "type", "links")} for item in org_matches(draft, call)],
            "people": people, "publication": "Check the organization's own Public stage after saving."}


def logo_bytes(path):
    data = path.read_bytes()
    if not data or len(data) > 5 * 1024 * 1024:
        raise ValueError("Logo must be a nonempty image of at most 5 MB.")
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        mime, ext = "image/png", "png"
    elif data.startswith(b"\xff\xd8\xff"):
        mime, ext = "image/jpeg", "jpg"
    elif data[:6] in (b"GIF87a", b"GIF89a"):
        mime, ext = "image/gif", "gif"
    elif data.startswith(b"RIFF") and data[8:12] == b"WEBP":
        mime, ext = "image/webp", "webp"
    else:
        raise ValueError("Logo must be PNG, JPEG, GIF or WebP.")
    return data, mime, ext


def upload_logo(token, org_id, path):
    data, mime, ext = logo_bytes(path)
    boundary = "MetisProfile" + hashlib.sha256(data).hexdigest()[:24]
    body = (f'--{boundary}\r\nContent-Disposition: form-data; name="logo"; filename="logo.{ext}"\r\nContent-Type: {mime}\r\n\r\n'.encode()
            + data + f"\r\n--{boundary}--\r\n".encode())
    request = Request(api.METIS + f"/holons/{org_id}/logo", data=body,
                      headers={"Authorization": f"Bearer {token}", "User-Agent": api.UA,
                               "Content-Type": f"multipart/form-data; boundary={boundary}"})
    with build_opener(api.NoRedirect()).open(request, timeout=20) as response:
        return api.decode_json(response.read())


class Text(HTMLParser):
    def __init__(self, html):
        super().__init__()
        self.parts = []
        self.feed(html)

    def handle_data(self, data):
        self.parts.extend(data.split())


def apply(draft, expected, call, upload, progress):
    if draft["sha256"] != expected:
        raise ValueError("The Markdown file changed since review. Show the new draft before applying.")
    org_id = draft["meta"].get("org_id")
    matches = org_matches(draft, call)
    payload = {"name": draft["meta"]["name"], "description": draft["html"], "links": draft["links"]}
    if org_id:
        current = call(f"/holons/{org_id}")
        if current["type"] != "organisation":
            raise ValueError("Selected org_id is not an Organisation; resolve the target manually.")
        if any(item["id"] != org_id and any(value in (item.get("links") or {}).values() for value in draft["links"].values()) for item in matches):
            raise ValueError("A source/link belongs to a different record. Resolve the duplicate before updating.")
        payload["links"] = {**(current.get("links") or {}), **draft["links"]}
        saved = call(f"/holons/{org_id}/update", body=payload)["holon"]
    else:
        if matches:
            raise ValueError("Possible existing organization(s): " + ", ".join(str(x["id"]) for x in matches) + ". Review and set org_id; no record created.")
        saved = call("/holons", body=payload)["holon"]
        org_id = saved["id"]
    progress({"saved_org_id": org_id, "slug": saved["slug"], "next": "Set org_id in the review draft before resuming a partial run."})
    if draft["logo"]:
        upload(org_id, draft["logo"])
    verified = call(f"/holons/{org_id}")
    if Text(verified["description"]).parts != Text(draft["html"]).parts:
        raise ValueError(f"Organization {org_id} was saved but profile text differs on readback. Inspect it before retrying.")
    if any(verified.get("links", {}).get(key) != value for key, value in payload["links"].items()):
        raise ValueError(f"Organization {org_id} was saved but links differ on readback.")
    if draft["logo"] and not verified.get("logo_url"):
        raise ValueError(f"Organization {org_id} has no logo after upload.")
    return {"org_id": org_id, "name": verified["name"], "logo_url": verified.get("logo_url"),
            "edit_url": f'https://app.the-gathering.earth/{verified["slug"]}/about/?tab=about',
            "publication": "Not verified by this helper. Check Public stage and rendered public page with the agent.",
            "people": "No people or memberships written. Apply only the separately selected people using the METIS skill."}


def emit(value):
    print(json.dumps(value, ensure_ascii=False), flush=True)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    start = commands.add_parser("prompt", help="Create a Markdown draft and print the agent research prompt; offline")
    start.add_argument("source")
    start.add_argument("--draft", type=Path, required=True)
    for name in ("inspect", "apply"):
        sub = commands.add_parser(name, help="Read-only METIS match lookup" if name == "inspect" else "Write the reviewed organization; agent handles publication and selected people")
        sub.add_argument("draft", type=Path)
        if name == "apply":
            sub.add_argument("--sha256", required=True, help="Hash from the reviewed inspect output")
    args = parser.parse_args(argv)
    try:
        if args.command == "prompt":
            print(prompt(args.source, args.draft))
            return 0
        draft = load_draft(args.draft)
        if args.command == "apply" and draft["sha256"] != args.sha256:
            raise ValueError("The Markdown file changed since review; inspect and review it again.")
        credentials = api.read_credentials()
        if api.missing_credentials(credentials):
            raise ValueError("METIS credentials are missing. See automation/metis/README.md; do not paste secrets into chat.")
        with api.session(credentials) as (token, _):
            def call(path, body=None):
                return api.call(path, token, body=body)
            if args.command == "inspect":
                emit(inspect(draft, call))
            else:
                emit(apply(draft, args.sha256, call, lambda org_id, path: upload_logo(token, org_id, path), emit))
        return 0
    except HTTPError as error:
        print(f"METIS HTTP {error.code}; stopped. Inspect the record/candidates before retrying; earlier writes may have completed.", file=sys.stderr)
        return 1
    except ImportError:
        print("Install automation/metis/organisation-profile/requirements.txt in your Python environment.", file=sys.stderr)
        return 1
    except (OSError, ValueError, api.HTTPException) as error:
        # Avoid printing network errors which may contain authentication material.
        message = str(error) if isinstance(error, ValueError) else type(error).__name__
        print(f"Stopped: {message} Earlier writes may have completed; inspect before retrying.", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
