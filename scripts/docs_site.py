"""Make the docs site's app pages from each app's own folder, so the two can't drift apart.

MkDocs runs this as a hook. The guide and the changelog are the files Home Assistant shows
in the app's tabs. The name, the version and the rest come from config.yaml. docs/apps.json
adds a one-line description and the order. The build stops when an app is missing there.
"""

import hashlib
import html
import json
import re
from pathlib import Path
from urllib.parse import quote

import yaml
from mkdocs.exceptions import PluginError
from mkdocs.structure.files import File

ROOT = Path(__file__).resolve().parents[1]
REPO = "https://github.com/JustBeanie/ha-addons"
# Supervisor names an app after the repository it came from.
PREFIX = hashlib.sha1(REPO.lower().encode(), usedforsecurity=False).hexdigest()[:8]
MY = "https://my.home-assistant.io/redirect"
LINK = re.compile(r"\]\((?!https?://|#|mailto:)([^)\s#]+)(#[^)\s]*)?\)")


def read():
    """The apps in docs/apps.json, each with its manifest."""
    apps = json.loads((ROOT / "docs/apps.json").read_text(encoding="utf-8"))
    listed = {app["folder"] for app in apps}
    present = {path.parent.name for path in ROOT.glob("*/config.yaml")}
    if listed != present:
        raise PluginError(f"docs/apps.json and the app folders differ: {', '.join(sorted(listed ^ present))}")
    for app in apps:
        manifest = yaml.safe_load((ROOT / app["folder"] / "config.yaml").read_text(encoding="utf-8"))
        app |= {key: manifest.get(key) for key in ("name", "slug", "version", "arch", "stage")}
    return apps


def body(app, name):
    """One of the app's files without its title, with links that work on the site."""
    text = (ROOT / app["folder"] / name).read_text(encoding="utf-8")
    text = re.sub(r"\A\s*# .+\n+(?:## About\n+)?", "", text)

    def link(match):
        target, anchor = match[1], match[2] or ""
        if target == "CHANGELOG.md":
            return f"](changelog.md{anchor})"
        if target == app["guide"]:
            return f"](index.md{anchor})"
        return f"]({REPO}/blob/main/{app['folder']}/{target}{anchor})"

    parts = re.split(r"(^```.*?^```[^\n]*$)", text, flags=re.M | re.S)  # leave code blocks alone
    return "".join(part if i % 2 else LINK.sub(link, part) for i, part in enumerate(parts))


def guide(app):
    install = f"{MY}/supervisor_addon/?addon={PREFIX}_{app['slug']}&repository_url={quote(REPO, safe='')}"
    # An app with a docs site of its own gets a button to it.
    docs = f"[{app['name']} docs]({app['docs']}){{ .md-button }}\n" if "docs" in app else ""
    stage = "<div><dt>Stage</dt><dd>Experimental</dd></div>" if app["stage"] == "experimental" else ""
    return f"""---
title: {json.dumps(app["name"])}
description: {json.dumps(app["text"])}
---

# {app["name"]}

<p class="lead">{html.escape(app["text"])}</p>

<dl class="facts">
<div><dt>Version</dt><dd><a href="changelog/">{app["version"]}</a></dd></div>
<div><dt>Runs on</dt><dd>{" and ".join(sorted(app["arch"]))}</dd></div>
{stage}
</dl>

[Open in Home Assistant]({html.escape(install)}){{ .md-button .md-button--primary }}
{docs}[Source on GitHub]({REPO}/tree/main/{app["folder"]}){{ .md-button }}

{body(app, app["guide"])}
"""


def changelog(app):
    return f"""---
title: {json.dumps(app["name"] + " changelog")}
description: {json.dumps("What changed in each version of " + app["name"])}
---

# {app["name"]} changelog

{body(app, "CHANGELOG.md")}
"""


def shelf(apps):
    """The apps on the home page, each with its spot in the banner. Its layers zoom at their own speed on hover."""
    def picture(app):
        origins = ("50% 50%", *app["zoom"])
        layers = "".join(f'<img src="images/{app["page"]}-{part}.webp" width="730" height="456" loading="lazy" alt="" '
                         f'style="transform-origin:{origin}">' for part, origin in zip(("back", "mid", "front"), origins))
        return f'<span class="window" role="img" aria-label="{html.escape(app["spot"])}">{layers}</span>'

    cards = "\n".join(
        f'<li><a href="apps/{app["page"]}/">{picture(app)}<strong>{app["name"]}'
        f'{" <em>Experimental</em>" if app["stage"] == "experimental" else ""}</strong>'
        f'<span>{html.escape(app["text"])}</span></a></li>'
        for app in apps)
    return f'<ul class="shelf">\n{cards}\n</ul>'


def on_config(config):
    pages = [{app["name"]: [{"Guide": f"apps/{app['page']}/index.md"},
                            {"Changelog": f"apps/{app['page']}/changelog.md"}]} for app in read()]
    config.nav = [{"Apps": pages} if "Apps" in item else item for item in config.nav]
    # Rebuild during `mkdocs serve` when an app's own files change.
    config.watch.extend(str(ROOT / app["folder"]) for app in read())
    return config


def on_files(files, config):
    for app in read():
        files.append(File.generated(config, f"apps/{app['page']}/index.md", content=guide(app)))
        files.append(File.generated(config, f"apps/{app['page']}/changelog.md", content=changelog(app)))
    return files


def on_page_markdown(markdown, page, config, files):
    page.meta.setdefault("template", "page.html")  # adds what a shared link shows
    if page.file.src_uri == "index.md":
        markdown = markdown.replace("<!-- shelf -->", shelf(read()))
    return markdown
