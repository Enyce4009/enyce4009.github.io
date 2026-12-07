"""Basic static HTML structure and link checks; no third-party dependencies."""
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit, unquote
from urllib.request import Request, urlopen
import sys

ROOT = Path(__file__).resolve().parents[1]
errors = []
external = set()
class Page(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.ids = set()
        self.links = []
        self.tags = []
    def handle_starttag(self, tag, attrs):
        self.tags.append(tag)
        attrs = dict(attrs)
        if "id" in attrs:
            if attrs["id"] in self.ids:
                errors.append("Duplicate id: " + attrs["id"])
            self.ids.add(attrs["id"])
        for key in ("href", "src"):
            if attrs.get(key):
                self.links.append(attrs[key])
pages = {}
for path in ROOT.glob("*.html"):
    page = Page()
    page.feed(path.read_text(encoding="utf-8"))
    page.close()
    pages[path] = page
    for tag in ("html", "head", "title", "body", "main", "h1"):
        if page.tags.count(tag) != 1:
            errors.append(f"{path.name}: expected one {tag}")
for path, page in pages.items():
    for link in page.links:
        url = urlsplit(link)
        if url.scheme in ("http", "https"):
            external.add(link)
            continue
        if url.scheme or url.netloc:
            continue
        target = (ROOT / unquote(url.path.lstrip("/"))) if url.path.startswith("/") else (path.parent / unquote(url.path)) if url.path else path
        if target.is_dir():
            target = target / "index.html"
        target = target.resolve()
        if not target.is_file():
            errors.append(f"{path.name}: missing {link}")
        elif url.fragment and target in pages and unquote(url.fragment) not in pages[target].ids:
            errors.append(f"{path.name}: missing fragment {link}")
for link in sorted(external):
    try:
        with urlopen(Request(link, headers={"User-Agent": "WebsiteQualityCheck/1.0"}), timeout=8) as response:
            print(f"External {response.status}: {link}")
    except Exception as exc:
        print(f"::warning::External link not verified: {link}: {exc}")
for error in errors:
    print(error, file=sys.stderr)
sys.exit(bool(errors))
