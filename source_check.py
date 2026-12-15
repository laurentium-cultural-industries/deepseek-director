"""Static gate for a Director packet. Never imports or evaluates the submitted file."""
import json, re, shutil, subprocess, sys
from html.parser import HTMLParser
from pathlib import Path
import xml.etree.ElementTree as ET

class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.tags = set()
        self.ends = set()
    def handle_starttag(self, tag, attrs):
        self.tags.add(tag)
    def handle_endtag(self, tag):
        self.ends.add(tag)

def check(p):
    if p.is_symlink() or p.stat().st_size > 524288:
        raise ValueError("Use an ordinary file up to 512 KiB")
    data = p.read_text(encoding="utf-8-sig")
    if not data.strip() or "\x00" in data:
        raise ValueError("Blank or binary file")
    if p.suffix == ".py":
        compile(data, str(p), "exec", dont_inherit=True)
    elif p.suffix == ".json":
        def invalid(_): raise ValueError("Non-JSON numeric constant")
        json.loads(data, parse_constant=invalid)
    elif p.suffix == ".html":
        page = Page()
        page.feed(data)
        page.close()
        if not ({"html", "body", "title"} <= page.tags & page.ends):
            raise ValueError("Include explicit html, title and body tags with closing tags")
    elif p.suffix == ".svg":
        if re.search("<!(?:DOCTYPE|ENTITY)", data, re.I) or ET.fromstring(data).tag != "{http://www.w3.org/2000/svg}svg":
            raise ValueError("Use standalone SVG without entities or a DTD")
    elif p.suffix in (".js", ".mjs", ".cjs"):
        node = shutil.which("node")
        if not node or Path(node).resolve().parent == p.resolve().parent:
            raise ValueError("Node.js must be installed outside the project")
        subprocess.run([node, "--check", str(p.resolve())], check=True, timeout=15)
    else:
        raise ValueError("Unsupported format")
    print("Static structure passed. Function and visual review remain separate.")

if __name__ == "__main__":
    check(Path(sys.argv[1]))
