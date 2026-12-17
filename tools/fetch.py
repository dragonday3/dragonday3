#!/usr/bin/env python3
"""Fetch Kairavi's repo progress into tools/repos.json (read by gen.py).

Per public, non-fork repo: last push date, latest tag, the README's "**Status: ...**"
line and a "N real places" count if present. Only overwrites repos.json when every
call succeeds, so a failed run keeps the last good data.

Run:  GH_TOKEN=$(gh auth token) py -3.10 tools/fetch.py   (token optional, raises rate limit)
"""
import os, re, json, base64, urllib.error, urllib.request

USER = "dragonday3"
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "repos.json")
STATUS_RE = re.compile(r"\*\*Status:\s*(.+?)\.?\*\*", re.S)
PLACES_RE = re.compile(r"([\d,]{4,}) real places")
HELDOUT_RE = re.compile(r"ours (\d+)/(\d+).*?SigmaHQ (\d+)/\d+")


def heldout():
    """purple-detection-lab's ATT&CK Navigator layer -> [[technique, ours, sigmahq, files], ...]."""
    layer = json.loads(base64.b64decode(get(f"/repos/{USER}/purple-detection-lab/contents/layers/heldout_detection.json")["content"]))
    rows = []
    for t in layer["techniques"]:
        m = HELDOUT_RE.search(t.get("comment", ""))
        if m:
            rows.append([t["techniqueID"], int(m[1]), int(m[3]), int(m[2])])
    return rows


def get(path):
    req = urllib.request.Request("https://api.github.com" + path,
                                 headers={"Accept": "application/vnd.github+json", "User-Agent": "profile-terminal"})
    tok = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
    if tok:
        req.add_header("Authorization", "Bearer " + tok)
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.load(r)


def readme(name):
    try:
        return base64.b64decode(get(f"/repos/{USER}/{name}/readme")["content"]).decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return ""
        raise


def clean(status):
    """First sentence of a README status, markdown links/code reduced to their text."""
    status = re.sub(r"\[`?([^\]`]+)`?\]\([^)]*\)", r"\1", " ".join(status.split()))
    return status.split(". ")[0].strip(" .`")


def main():
    out = {}
    for r in get(f"/users/{USER}/repos?per_page=100&sort=pushed"):
        if r["fork"] or r["private"] or r["name"] == USER:
            continue
        tags = get(f"/repos/{USER}/{r['name']}/tags?per_page=1")
        text = readme(r["name"])
        st, pl = STATUS_RE.search(text), PLACES_RE.search(text)
        out[r["name"]] = {
            "pushed": r["pushed_at"][:10],
            "tag": tags[0]["name"] if tags else None,
            "status": clean(st.group(1)) if st else None,
            "places": pl.group(1) if pl else None,
            "desc": r["description"],
        }
    if "purple-detection-lab" in out:
        out["purple-detection-lab"]["heldout"] = heldout()
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=1, ensure_ascii=False, sort_keys=True)
    print("wrote", OUT, len(out), "repos")


if __name__ == "__main__":
    assert HELDOUT_RE.search("ours 7/19 (37%); SigmaHQ 11/19 (58%)").groups() == ("7", "19", "11")
    assert clean("done. The write-up is [`REPORT.md`](REPORT.md).") == "done"
    main()
