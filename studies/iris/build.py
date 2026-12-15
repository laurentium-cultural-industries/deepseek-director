"""Assemble an offline, dependency-free Iris from the sources."""
from pathlib import Path
here=Path(__file__).resolve().parent
def read(path):
    return path.read_text(encoding="utf-8")
def build():
    css=here.parent/"trace"/"type.css"
    if not css.is_file():
        css=here.parent/"commission"/"type.css"
    engine="\n;\n".join(read(here/name) for name in ("iris.js","cpu.js","gl.js"))
    shell=read(here/"shell.html")
    assert shell.count("/* FONT */")==shell.count("/* ENGINE */")==1
    html=shell.replace("/* FONT */",read(css)).replace("/* ENGINE */",engine)
    (here/"Iris.html").write_bytes(html.encode())
if __name__=="__main__":build()
