"""Offline Motion Foundry lookup. No network access. Pillow only for --sheet."""
import argparse
import json
import os
from pathlib import Path
import re
import unicodedata

DEFAULT = Path(os.environ.get("LCI_FOUNDRY", r"D:\render\film-90s\motion-foundry"))
PRIVATE = re.compile(r"video[-_ ]?0?7\b|personal[-_ ]stills|lexi-1318-videos\b", re.I)
# Small, explicit vocabulary for the studio. Unmapped words still match literally.
TERMS = """
koi кои 锦鲤 錦鯉
fish fishes рыба рыбы 鱼 魚
orbit орбита 轨道
epicycles epicycle эпициклы 本轮
grain зерно зернистость 颗粒 胶片颗粒
glass стекло 玻璃
ascii аски 字符画
mandelbrot мандельброт мандельброта 曼德勃罗
fractal фрактал 分形
zoom зум приближение 缩放
spring springs пружина пружины 弹簧
motion движение 动效
type typography типографика 排版
font fonts шрифт шрифты 字体
glyph glyphs глиф глифы 字形
title titles заголовок 标题
captions subtitles субтитры 字幕
hanzi иероглифы 汉字
sound аудио звук 声音 音效
music музыка 音乐
beat beats ритм 节拍
dark темный тёмный 暗色
light свет 光线
camera камера 相机
transition переход 转场
grid сетка 网格
poster плакат 海报
constructivism конструктивизм 构成主义
""".strip()
ALIASES = {w: line.split()[0] for line in TERMS.splitlines() for w in line.split()}


def tokens(value):
    s = unicodedata.normalize("NFKC", str(value)).casefold()
    words = set(re.findall(r"[^\W_]+", s))
    words.update(w for w in ALIASES if "\u3400" <= w[0] <= "\u9fff" and w in s)
    return {ALIASES.get(w, w) for w in words}


def _rows(root):
    catalogue = {}
    table = root / "CATALOGUE.md"
    if table.is_file():
        for line in table.read_text(encoding="utf-8-sig").splitlines():
            match = re.match(r"\|\s*\[([^]]+)\]\(components/", line)
            if match and not PRIVATE.search(line):
                catalogue[match[1]] = " ".join(line.split("|")[2:6])
    for path in sorted((root / "components").glob("*/component.json")):
        if PRIVATE.search(path.parent.name):
            continue
        item = json.loads(path.read_text(encoding="utf-8-sig"))
        key = item.get("name") or path.parent.name
        note = catalogue.pop(key, "")
        preview = item.get("preview") or {}
        poster = preview.get("poster") if isinstance(preview, dict) else None
        yield "component", key, item, note, path, path.parent / (poster or "poster.png")
    for key, note in catalogue.items():
        yield "component", key, {"title": note}, "", table, root / "components" / key / "poster.png"
    refs = root / "refs" / "refs.json"
    if refs.is_file():
        for item in json.loads(refs.read_text(encoding="utf-8-sig")):
            if PRIVATE.search(str(item)):
                continue
            path = root / (item.get("card_path") or "refs/refs.json")
            thumb = refs.parent / (item.get("thumb") or "")
            yield "ref", item["slug"], item, "", path if path.is_file() else refs, thumb


def _rank(root, query, limit):
    if limit <= 0 or PRIVATE.search(query):
        return []
    terms = tokens(query) - {"the", "a", "of", "in", "with", "and", "на", "и", "с"}
    if not terms:
        return []
    rows = []
    for kind, key, item, note, path, thumb in _rows(root):
        if PRIVATE.search(str(item)) or not path.resolve().is_relative_to(root):
            continue
        title = item.get("title") or key
        desc = item.get("summary") or item.get("description") or ""
        fields = (key, title, [item.get("tags"), item.get("kind") or item.get("type")],
                  [desc, note, item.get("what_we_took"), item.get("used_in"), item.get("source_film")])
        groups = [tokens(f) - {"none"} for f in fields]
        scores = [max((v for v, g in zip((9, 6, 4, 2), groups) if t in g), default=0) for t in terms]
        if not any(scores):
            continue
        score = sum(scores) + 10 * sum(bool(v) for v in scores)
        if key.casefold() == query.strip().casefold():
            score += 100
        summary = " — ".join(filter(None, [title, desc]))
        row = dict(kind=kind, id=key, summary=" ".join(summary.split())[:290],
                   path=path.relative_to(root).as_posix(), score=score)
        rows.append((row, thumb))
    rows.sort(key=lambda pair: (-pair[0]["score"], pair[0]["id"]))
    top = rows[:limit]
    if len(top) >= 2 and len({r["kind"] for r, _ in top}) == 1:
        other = next((p for p in rows if p[0]["kind"] != top[0][0]["kind"]), None)
        if other:
            top[-1] = other
    return top


def search(root: Path, query: str, limit: int = 6) -> list[dict]:
    """Rank local metadata and return relative source paths. Do not scan source messages."""
    return [r for r, _ in _rank(Path(root).resolve(), query, limit)]


def sheet(root, rows, output):
    """Keep only matched, decodable images inside the library and preserve aspect ratios."""
    from PIL import Image, ImageDraw, ImageFont
    tiles = []
    for row, path in rows:
        if not path.is_file() or not path.resolve().is_relative_to(root) or PRIVATE.search(str(path)):
            continue
        try:
            with Image.open(path) as source:
                source.thumbnail((400, 220), Image.Resampling.LANCZOS)
                tiles.append((row, source.convert("RGB")))
        except OSError:
            continue
    if not tiles:
        raise ValueError("No local images available for these matches. No sheet written.")
    cols = min(len(tiles), 3)
    canvas = Image.new("RGB", (424 * cols, 270 * ((len(tiles) + cols - 1) // cols)), "#101114")
    draw = ImageDraw.Draw(canvas)
    try:
        font = ImageFont.truetype("consola.ttf", 14)
    except OSError:
        font = ImageFont.load_default()
    for i, (row, tile) in enumerate(tiles):
        x, y = (i % cols) * 424, (i // cols) * 270
        canvas.paste(tile, (x + (424 - tile.width) // 2, y + (240 - tile.height) // 2))
        draw.text((x + 12, y + 240), row["kind"] + " / " + row["id"], font=font, fill="white")
    output.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(output, quality=93)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("query", nargs="+")
    cli.add_argument("--root", type=Path, default=DEFAULT)
    cli.add_argument("--limit", type=int, default=6)
    cli.add_argument("--sheet", type=Path, metavar="IMAGE")
    args = cli.parse_args()
    root = args.root.resolve()
    if not (root / "refs/refs.json").is_file() and not (root / "components").is_dir() and not (root / "CATALOGUE.md").is_file():
        cli.error("No Foundry collection at this root")
    matches = _rank(root, " ".join(args.query), args.limit)
    print(json.dumps([r for r, _ in matches], indent=2))
    if args.sheet:
        if args.sheet.resolve().is_relative_to(root):
            cli.error("Save the contact sheet outside the source collection")
        try:
            sheet(root, matches, args.sheet)
        except (ImportError, ValueError) as exc:
            cli.error(str(exc))
