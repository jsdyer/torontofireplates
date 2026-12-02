#!/usr/bin/env python3
"""Build a browser tool using Python's standard library; no network required."""
from html import escape
import json
from pathlib import Path
import re
import shutil
import tempfile
from urllib.parse import urlsplit

from search_metadata import add_search_metadata
from plates import comparison, directory

ROOT = Path(__file__).resolve().parents[1]
SLUG = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")


def metadata(root=ROOT):
    tool = json.loads((root / "tool.json").read_text(encoding="utf-8"))
    required = {"id", "title", "description", "category", "tags", "icon", "url", "source", "hosting", "access", "data_info"}
    if not isinstance(tool, dict) or set(tool) != required:
        raise ValueError("tool.json has missing or unknown fields")
    for key in required - {"tags", "data_info"}:
        if not isinstance(tool[key], str) or not tool[key].strip():
            raise ValueError(f"tool.json: {key} must be a nonempty string")
    if not SLUG.fullmatch(tool["id"]) or tool["url"] != f'/{tool["id"]}/' or tool["hosting"] != "project":
        raise ValueError("Use a lowercase tool ID, matching /id/ URL and project hosting")
    if not isinstance(tool["tags"], list) or not all(isinstance(t, str) and t.strip() for t in tool["tags"]):
        raise ValueError("tags must be an array of nonempty strings")
    if tool["access"] != "browser":
        raise ValueError("This starter produces an immediately usable browser tool; use access: browser")
    info = tool["data_info"]
    if (not isinstance(info, dict) or info.get("mode") not in ("snapshot", "live", "local", "reference", "mixed")
            or not isinstance(info.get("detail"), str) or not info["detail"].strip()):
        raise ValueError("Describe the tool's inputs for its homepage card in data_info")
    guide = (root / "README.md").read_text(encoding="utf-8")
    begin, end = "<!-- coolcode:guide -->", "<!-- /coolcode:guide -->"
    if guide.count(begin) != 1 or guide.count(end) != 1 or not guide.partition(begin)[2].partition(end)[0].strip() or guide.index(begin) > guide.index(end):
        raise ValueError("Include a practical README note between the coolcode:guide markers")
    source = urlsplit(tool["source"])
    if source.scheme != "https" or not source.hostname or source.username is not None or any(c.isspace() for c in tool["source"]) or "\\" in tool["source"]:
        raise ValueError("source must be an HTTPS URL without credentials or whitespace")
    return tool


def render_page(page, tool, asset_prefix):
    page = page.replace("{{ASSET_PREFIX}}", asset_prefix)
    for token, key in {"TITLE": "title", "DESCRIPTION": "description", "TOOL_ID": "id", "SOURCE_URL": "source"}.items():
        placeholder = "{{" + token + "}}"
        if placeholder not in page:
            raise ValueError(f"Missing template placeholder: {placeholder}")
        page = page.replace(placeholder, escape(tool[key], quote=True))
    slug = tool["id"]
    on_coolcode = (
        slug != "coolcode-tool-template"
        and tool["source"].rstrip("/") == f"https://github.com/jsdyer/{slug}"
    )
    site_markup = {
        "{{COMMITMENTS}}": ('<p data-coolcode-commitments><small>No CoolCode account · No ads · '
                            '<a href="/about/#our-commitments">How CoolCode works</a></small></p>'),
        "{{VISIT_COUNTER}}": '<script defer src="/assets/tool-metrics.js" referrerpolicy="no-referrer"></script>',
        "{{ISSUE_LINK}}": f'<a href="https://coolcode.ca/report/?tool={slug}" referrerpolicy="no-referrer">Report an issue</a>',
    }
    for placeholder, markup in site_markup.items():
        if placeholder not in page:
            raise ValueError(f"Missing template placeholder: {placeholder}")
        page = page.replace(placeholder, markup if on_coolcode else "")
    if re.search(r"\{\{[A-Z_]+\}\}", page):
        raise ValueError("Unresolved template placeholder in web/index.html")
    return add_search_metadata(page, tool, category="EducationalApplication")


def build(root=ROOT):
    tool = metadata(root)
    output = root / "dist"
    if output.is_symlink():
        raise ValueError("dist must not be a symlink")
    web = root / "web"
    if web.is_symlink() or any(p.is_symlink() for p in web.rglob("*")):
        raise ValueError("web/ must not contain symlinks")
    with tempfile.TemporaryDirectory(prefix="coolcode-tool-") as temporary:
        stage = Path(temporary) / "site"
        shutil.copytree(web, stage)
        template = (web / "index.html").read_text(encoding="utf-8")
        index = json.loads((root / 'data/plates.json').read_text(encoding='utf-8'))
        places = index['places']
        slugs = [place['slug'] for place in places]
        if not places or len(set(slugs)) != len(slugs) or not all(SLUG.fullmatch(slug) for slug in slugs):
            raise ValueError('Expected unique, safe place slugs')
        if list(index['editions']) != ['1884', '1890']:
            raise ValueError('Expected paired 1884 and 1890 editions')
        routes = []

        def save(route, record, prefix, title, content):
            output_dir = stage / route
            output_dir.mkdir(exist_ok=True, parents=True)
            brand = f'<a href="{prefix}">Toronto Fire Plates</a>' if route else ''
            page = template.replace('%%TOOL_HOME%%', brand).replace('%%CONTENT%%', content).replace('%%SEARCH_TITLE%%', escape(title))
            (output_dir / 'index.html').write_text(render_page(page, record, prefix), encoding='utf-8')
            routes.append(record['url'])

        save('', tool, './', 'Compare Toronto fire insurance maps from 1884 and 1890',
             comparison(index, places[0], './'))
        record = dict(tool, title='Toronto fire insurance plate index', url=tool['url'] + 'results/',
                      description='Browse matched 1884 and 1890 fire insurance maps of Toronto by place, from harbour rail yards to Davisville.')
        save('results', record, '../', record['title'], directory(index, '../'))
        for place in places:
            for year in index['editions']:
                if not (stage / 'maps' / f"{place['slug']}-{year}.webp").is_file():
                    raise ValueError(f"Missing {year} scan for {place['slug']}")
            route = 'results/' + place['slug'] + '/'
            title = place['title'] + ' in 1884 and 1890'
            record = dict(tool, title=title, description=place['description'], url=tool['url'] + route)
            save(route, record, '../../', title + ' | Toronto Fire Plates', comparison(index, place, '../../'))
        if tool['source'] == 'https://github.com/jsdyer/' + tool['id']:
            urls = ''.join(f'<url><loc>https://coolcode.ca{escape(url)}</loc></url>' for url in routes)
            (stage / 'sitemap.xml').write_text('<?xml version="1.0" encoding="UTF-8"?>\n'
                '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' + urls + '</urlset>\n')
        (stage / ".nojekyll").touch()
        if output.exists():
            shutil.rmtree(output)
        shutil.copytree(stage, output)
    print(f'Built dist/ for {tool["id"]}')


if __name__ == "__main__":
    try:
        build()
    except (OSError, ValueError) as exc:
        raise SystemExit(f"Build failed: {exc}")
