#!/usr/bin/env python3
"""檢查網站資料與產物的一致性（唯讀，不會修改任何檔案）。

用法：

    python check.py

檢查項目：
  - docs/markers.json 的格式、必填欄位、id 重複、座標範圍
  - 每個節點都有 content/<id>.md，而且 front matter 有 title
  - 每個節點都有 docs/details/<id>.html，且內容是最新版本
  - docs/map.html 含所有節點的彈窗連結、沒有殘留隨機 id 與多餘的 CDN
  - 站內相對連結與圖片都存在
  - music.json、favicon、分享圖等資源

發現錯誤時行程碼為 1，方便接到 CI 或 git hook。
"""

from __future__ import annotations

import html
import json
import re
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DOCS_DIR = BASE_DIR / "docs"
CONTENT_DIR = BASE_DIR / "content"
DETAILS_DIR = DOCS_DIR / "details"
MARKERS_PATH = DOCS_DIR / "markers.json"
MUSIC_PATH = DOCS_DIR / "music.json"
MAP_PATH = DOCS_DIR / "map.html"
INDEX_PATH = DOCS_DIR / "index.html"
NOT_FOUND_PATH = DOCS_DIR / "404.html"

REQUIRED_ASSETS = (
    DOCS_DIR / "favicon.svg",
    DOCS_DIR / "apple-touch-icon.png",
    DOCS_DIR / "assets" / "og-image.png",
)

PAGE_META = re.compile(r'<meta name="enea-page" content="([^"]*)"')
TITLE_TAG = re.compile(r"<title>(.*?)</title>", re.S)
HREF_SRC = re.compile(r'(?:href|src)="([^"]+)"')
RANDOM_ID = re.compile(r"_[0-9a-f]{32}\b")
FRONT_MATTER = re.compile(r"\A---\s*\n(.*?)\n---", re.S)

errors: list[str] = []
warnings: list[str] = []


def error(message: str) -> None:
    errors.append(message)


def warn(message: str) -> None:
    warnings.append(message)


def read_front_matter(path: Path) -> dict[str, str]:
    text = path.read_text(encoding="utf-8")
    match = FRONT_MATTER.match(text)
    if not match:
        return {}
    meta: dict[str, str] = {}
    for line in match.group(1).splitlines():
        if ":" in line:
            key, value = line.split(":", 1)
            meta[key.strip()] = value.strip()
    return meta


def check_markers() -> list[dict]:
    sys.path.insert(0, str(BASE_DIR))
    try:
        import app  # 只用到資料層，folium 是延後匯入
    except Exception as exc:  # pragma: no cover
        error(f"無法載入 app.py：{exc}")
        return []

    if not MARKERS_PATH.is_file():
        error(f"找不到 {MARKERS_PATH}")
        return []

    try:
        markers = app.load_markers()
    except SystemExit as exc:
        error(str(exc))
        return []

    marker_errors, marker_warnings = app.validate_markers(markers)
    errors.extend(marker_errors)
    warnings.extend(marker_warnings)

    valid_colors = {
        "red", "blue", "green", "purple", "orange", "darkred", "lightred",
        "beige", "darkblue", "darkgreen", "cadetblue", "darkpurple", "white",
        "pink", "lightblue", "lightgreen", "gray", "black", "lightgray",
    }
    for marker in markers:
        color = marker.get("color")
        if color is not None and color not in valid_colors:
            warn(f"節點 {marker.get('id')} 的 color「{color}」不是 Folium 支援的色名")

    return markers


def check_content(markers: list[dict]) -> set[str]:
    if not CONTENT_DIR.is_dir():
        error(f"找不到 {CONTENT_DIR}")
        return set()

    sources = {path.stem: path for path in CONTENT_DIR.glob("*.md")}
    for stem, path in sorted(sources.items()):
        meta = read_front_matter(path)
        if not meta.get("title"):
            error(f"content/{path.name} 缺少 front matter 的 title")

    marker_ids = {marker["id"] for marker in markers}
    for marker_id in sorted(marker_ids - set(sources)):
        error(f"節點 {marker_id} 找不到 content/{marker_id}.md")

    for orphan in sorted(set(sources) - marker_ids - {"main"}):
        warn(f"content/{orphan}.md 沒有對應的地圖節點")

    return marker_ids


def check_pages(markers: list[dict]) -> None:
    by_id = {marker["id"]: marker for marker in markers}

    for marker_id in sorted(by_id):
        page = DETAILS_DIR / f"{marker_id}.html"
        source = CONTENT_DIR / f"{marker_id}.md"

        if not page.is_file():
            error(f"找不到詳情頁 docs/details/{marker_id}.html（請執行 python build.py）")
            continue

        text = page.read_text(encoding="utf-8")
        meta = PAGE_META.search(text)
        if not meta:
            error(f"docs/details/{marker_id}.html 缺少 enea-page 標記（請重新建置）")
        elif meta.group(1) != marker_id:
            error(f"docs/details/{marker_id}.html 的 enea-page 是「{meta.group(1)}」")

        if source.is_file():
            expected = read_front_matter(source).get("title", "")
            actual = TITLE_TAG.search(text)
            actual_title = html.unescape(actual.group(1).strip()) if actual else ""
            if expected and actual_title != expected:
                error(
                    f"docs/details/{marker_id}.html 標題與 content/{marker_id}.md 不一致"
                    f"（{actual_title!r} != {expected!r}），請重新建置"
                )

            if source.stat().st_mtime > page.stat().st_mtime:
                warn(f"content/{marker_id}.md 比產物新，請執行 python build.py")


def check_map(markers: list[dict]) -> None:
    if not MAP_PATH.is_file():
        error(f"找不到 {MAP_PATH}（請執行 python build.py --map）")
        return

    text = MAP_PATH.read_text(encoding="utf-8")

    for marker in markers:
        if f'data-id="{marker["id"]}"' not in text:
            error(f"docs/map.html 沒有節點 {marker['id']} 的彈窗資料")

    if "popupopen" not in text:
        error("docs/map.html 缺少 popupopen 處理（點節點不會開文章）")

    if RANDOM_ID.search(text):
        error("docs/map.html 仍有隨機產生的 id，請重新建置")

    if "custom-map-script" not in text:
        error("docs/map.html 缺少 flyTo 腳本（custom-map-script）")

    for unwanted in ("bootstrap@", "netdna.bootstrapcdn.com"):
        if unwanted in text:
            error(f"docs/map.html 仍載入多餘資源：{unwanted}")


def check_site() -> None:
    if not INDEX_PATH.is_file():
        error("找不到 docs/index.html")
    else:
        index = INDEX_PATH.read_text(encoding="utf-8")
        for needle, label in (
            ('name="description"', "description"),
            ('property="og:title"', "og:title"),
            ('property="og:image"', "og:image"),
            ('property="og:url"', "og:url"),
            ('rel="icon"', "favicon"),
        ):
            if needle not in index:
                warn(f"docs/index.html 缺少 {label}")

    if not NOT_FOUND_PATH.is_file():
        warn("找不到 docs/404.html（GitHub Pages 會用預設的 404 頁）")

    for asset in REQUIRED_ASSETS:
        if not asset.is_file():
            error(f"找不到資源 {asset.relative_to(BASE_DIR)}")

    if MUSIC_PATH.is_file():
        try:
            songs = json.loads(MUSIC_PATH.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            error(f"docs/music.json 不是合法 JSON：{exc}")
            songs = []
        if not isinstance(songs, list):
            error("docs/music.json 的最外層必須是陣列")
            songs = []
        seen: set[str] = set()
        for song in songs:
            if not isinstance(song, dict) or not song.get("id") or not song.get("title"):
                error("docs/music.json 有項目缺少 id 或 title")
                continue
            if song["id"] in seen:
                error(f"docs/music.json 的 id 重複：{song['id']}")
            seen.add(song["id"])
    else:
        warn("找不到 docs/music.json")


def check_links() -> None:
    """掃描 docs/ 內所有 HTML 的站內相對連結與圖片。"""
    for path in sorted(DOCS_DIR.rglob("*.html")):
        text = path.read_text(encoding="utf-8")
        for match in HREF_SRC.finditer(text):
            target = match.group(1).strip()
            if not target or target.startswith(("#", "http://", "https://", "//", "mailto:", "data:")):
                continue
            target = target.split("#", 1)[0].split("?", 1)[0]
            if not target:
                continue
            resolved = (path.parent / target).resolve()
            if not resolved.exists():
                try:
                    shown = path.relative_to(BASE_DIR)
                except ValueError:
                    shown = path
                error(f"{shown} 連到不存在的檔案：{target}")


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")

    markers = check_markers()
    if markers:
        check_content(markers)
        check_pages(markers)
        check_map(markers)
    check_site()
    check_links()

    for message in errors:
        print(f"[錯誤] {message}")
    for message in warnings:
        print(f"[警告] {message}")

    if errors:
        print(f"檢查失敗：{len(errors)} 個錯誤、{len(warnings)} 個警告")
        return 1

    print(f"檢查通過：{len(markers)} 個節點、{len(warnings)} 個警告")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
