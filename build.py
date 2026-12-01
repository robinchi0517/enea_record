#!/usr/bin/env python3
"""把 content/*.md 產生為 docs/details/*.html，並重建地圖。

用法：

    python build.py          # 詳情頁 + 地圖，一次重建
    python build.py --pages  # 只重建詳情頁
    python build.py --map    # 只重建地圖

內容在 content/*.md（Markdown），版面在 templates/detail.html，
產物在 docs/details/*.html —— 產物是給瀏覽器用的，請改來源而不要改產物。
"""

from __future__ import annotations

import html
import re
import sys
from pathlib import Path

try:
    import markdown
except ImportError:  # pragma: no cover
    sys.exit("缺少 markdown 套件，請先執行：pip install -r requirements.txt")

BASE_DIR = Path(__file__).resolve().parent
CONTENT_DIR = BASE_DIR / "content"
TEMPLATE_PATH = BASE_DIR / "templates" / "detail.html"
OUTPUT_DIR = BASE_DIR / "docs" / "details"
SITE_URL = "https://robinchi0517.github.io/enea_record"
OG_IMAGE = f"{SITE_URL}/assets/og-image.png"

# 只有這些副檔名會被視為「由 content/ 產生」的產物
GENERATED_SUFFIXES = (".html",)


def make_description(body: str, limit: int = 90) -> str:
    """取正文第一段當 meta description，沒有 front matter 描述時使用。"""
    # 引文通常是詩意片段，當描述不如正文第一段精準
    plain = re.sub(r"<blockquote>.*?</blockquote>", "", body, flags=re.S)

    text = ""
    for paragraph in re.findall(r"<p>(.*?)</p>", plain, re.S):
        text = re.sub(r"<[^>]+>", "", paragraph)
        text = html.unescape(text).replace("\u3000", " ")
        text = re.sub(r"\s+", " ", text).strip()
        if text:
            break
    if not text:
        text = re.sub(r"<[^>]+>", " ", plain)
        text = html.unescape(text).replace("\u3000", " ")
        text = re.sub(r"\s+", " ", text).strip()
    if len(text) > limit:
        text = text[:limit].rstrip() + "…"
    return text


def render_page(template: str, source: Path, body: str, title: str, description: str) -> str:
    page_id = source.stem
    return (
        template.replace("{id}", html.escape(page_id))
        .replace("{title}", html.escape(title))
        .replace("{description}", html.escape(description, quote=True))
        .replace("{canonical}", html.escape(f"{SITE_URL}/details/{page_id}.html", quote=True))
        .replace("{og_image}", html.escape(OG_IMAGE, quote=True))
        .replace("{content}", body)
    )


def prepare(text: str) -> str:
    """Markdown 會吃掉行首空白；把行首全形空格換成實體，讓內文的縮排原樣保留。"""
    return re.sub(
        r"(?m)^((?:>[ ]?)*)(\u3000+)",
        lambda m: m.group(1) + "&#12288;" * len(m.group(2)),
        text,
    )


def build_pages() -> int:
    if not TEMPLATE_PATH.is_file():
        print(f"[錯誤] 找不到版面模板 {TEMPLATE_PATH}")
        return 1

    sources = sorted(CONTENT_DIR.glob("*.md"))
    if not sources:
        print(f"[錯誤] {CONTENT_DIR} 裡沒有任何 .md")
        return 1

    template = TEMPLATE_PATH.read_text(encoding="utf-8")
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    rendered = 0
    warnings: list[str] = []

    for source in sources:
        text = source.read_text(encoding="utf-8")
        md = markdown.Markdown(extensions=["meta", "nl2br", "sane_lists"])
        body = md.convert(prepare(text))

        title_values = md.Meta.get("title")
        if not title_values:
            warnings.append(f"{source.name} 缺少 front matter 的 title，暫用檔名")
            title = source.stem
        else:
            title = title_values[0]

        description_values = md.Meta.get("description")
        description = (
            description_values[0].strip() if description_values else ""
        ) or make_description(body)

        page = render_page(template, source, body, title, description)
        (OUTPUT_DIR / f"{source.stem}.html").write_text(page, encoding="utf-8")
        rendered += 1

    # 有 .md 卻沒有對應節點的內容（main 為首頁導言，不算孤兒）
    source_stems = {source.stem for source in sources}
    try:
        from app import load_markers

        marker_ids = {marker["id"] for marker in load_markers()}
    except Exception as exc:  # 沒有 folium 時仍可只產頁面
        marker_ids = set()
        warnings.append(f"無法讀取 markers.json 交叉檢查（{exc}）")

    if marker_ids:
        for orphan in sorted(source_stems - marker_ids - {"main"}):
            warnings.append(f"content/{orphan}.md 沒有對應的地圖節點")

        missing = sorted(marker_ids - source_stems)
        if missing:
            for marker_id in missing:
                print(f"[錯誤] 節點 {marker_id} 找不到 content/{marker_id}.md")
            print("產圖中止：請先補上缺少的內容檔。")
            return 1

    stray = sorted(
        path.name
        for path in OUTPUT_DIR.glob("*")
        if path.suffix in GENERATED_SUFFIXES and path.stem not in source_stems
    )
    for name in stray:
        warnings.append(f"docs/details/{name} 沒有對應的 content/*.md，可考慮刪除")

    for warning in warnings:
        print(f"[警告] {warning}")

    print(f"詳情頁已生成：{rendered} 頁")
    return 0


def main(argv: list[str]) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")

    only_pages = "--pages" in argv
    only_map = "--map" in argv
    if only_pages and only_map:
        print("[錯誤] --pages 與 --map 不能同時使用")
        return 1

    do_pages = only_pages or not only_map
    do_map = only_map or not only_pages

    if do_pages:
        code = build_pages()
        if code:
            return code

    if do_map:
        import app

        return app.main()

    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
