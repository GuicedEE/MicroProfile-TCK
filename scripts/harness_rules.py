"""Capture the governing instructions separately from candidate assertions."""
from hashlib import sha256
import json
from pathlib import Path
import urllib.request
import zipfile

folder = Path("target/harness-proof")
rules = {}


def read(url):
    with urllib.request.urlopen(url, timeout=45) as response:
        return response.read()


def record(url, raw, start, length):
    text = raw.decode()
    offset = text.index(start)
    rules[url] = dict(sha256=sha256(raw).hexdigest(), excerpt=text[offset:offset + length])


url = "https://api.github.com/repos/GuicedEE/MicroProfile-TCK/issues/21"
issue = json.loads(read(url))
if issue["state_reason"] != "completed" or issue["state"] != "closed":
    raise ValueError("Recheck approved signature scope")
body = issue["body"]
for value in ["72390279d88b7e5f9f588846870e6eb7efab8ef49834f730dc43d886927506c2",
              "5f65fdaf424eee2b55e1d882ba9bb376be93fb09b37b808be6e22e8851c909fe"]:
    if value not in body:
        raise ValueError("Approved API or signature map changed")
rules[url] = {key: issue[key] for key in ("html_url","state","state_reason","closed_at","updated_at","body")}
config = "https://raw.githubusercontent.com/eclipse/microprofile-config/5fe40c3a4d5288da46314e19e90d59c45c12bf8e/tck/README.adoc"
jsonp = "https://raw.githubusercontent.com/jakartaee/jsonp-api/a069fcebfdccbf066c30bc32a72312e91478d43a/tck/tck-docs/userguide/src/main/jbake/content/using.adoc"
record(config, read(config), "The TCK uses", 4500)
record(jsonp, read(jsonp), "The {TechnologyShortName} TCK uses", 4500)
with zipfile.ZipFile("target/jakarta-inject/distribution.zip") as archive:
    name = "jakarta.inject-tck-2.0.2/README.adoc"
    record(name, archive.read(name), "=== Running the TCK", 3400)
with zipfile.ZipFile("target/core-profile/distribution.zip") as archive:
    name = "core-profile-tck-10.0.1/doc/core-profile-tck-reference-guide.html"
    record(name, archive.read(name), "CDI builds on Jakarta Annotations", 680)
(folder/"upstream-rules.json").write_text(json.dumps(rules,indent=2))
