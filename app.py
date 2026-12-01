#!/usr/bin/env python3
"""產生 docs/map.html（Folium 地圖）。

用法（在任何目錄執行都可以，路徑以本檔所在位置為基準）：

    python app.py

資料來源只有一份：docs/markers.json
節點的詳情頁網址一律由 id 推導為 details/<id>.html，
前端 docs/js/main.js 也使用同一條規則，因此不會再有兩個連結來源不同步的問題。
"""

from __future__ import annotations

import html
import json
import re
import sys
from pathlib import Path
from typing import Any

BASE_DIR = Path(__file__).resolve().parent
DOCS_DIR = BASE_DIR / "docs"
MARKERS_PATH = DOCS_DIR / "markers.json"
DETAILS_DIR = DOCS_DIR / "details"
MAP_CSS_PATH = DOCS_DIR / "css" / "map.css"
MAP_JS_PATH = DOCS_DIR / "js" / "map.js"
OUTPUT_PATH = DOCS_DIR / "map.html"

TILE_URL = (
    "https://tile.jawg.io/jawg-light/{z}/{x}/{y}{r}.png"
    "?access-token=Z31fVQ0pfbHIKPxrAXsQkLlEBYUDxZUK1p46RcHSaEn0ikq6f2UisM5dFliZ9SM9"
)
TILE_ATTR = (
    '<a href="https://jawg.io" title="Tiles Courtesy of Jawg Maps" target="_blank">'
    "&copy; <b>Jawg</b>Maps</a> &copy; "
    '<a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
)

ID_PATTERN = re.compile(r"^[A-Za-z0-9_-]+$")
REQUIRED_FIELDS = ("id", "coords", "year", "summary", "title")


def detail_page(marker_id: str) -> str:
    """節點 id → 詳情頁網址（相對於 docs/）。後端與前端共用這條規則。"""
    return f"details/{marker_id}.html"


def load_markers(path: Path = MARKERS_PATH) -> list[dict[str, Any]]:
    if not path.is_file():
        sys.exit(f"[錯誤] 找不到 {path}")
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        sys.exit(f"[錯誤] {path} 不是合法 JSON：{exc}")
    if not isinstance(data, list):
        sys.exit(f"[錯誤] {path} 的最外層必須是陣列")
    return data


def validate_markers(markers: list[dict[str, Any]]) -> tuple[list[str], list[str]]:
    """回傳 (錯誤, 警告)。錯誤會中止產圖，警告只提示。"""
    errors: list[str] = []
    warnings: list[str] = []
    seen: set[str] = set()

    for index, marker in enumerate(markers, start=1):
        label = f"第 {index} 筆（id={marker.get('id', '?')}）"

        missing = [field for field in REQUIRED_FIELDS if field not in marker]
        if missing:
            errors.append(f"{label} 缺少欄位：{', '.join(missing)}")
            continue

        marker_id = marker["id"]
        if not isinstance(marker_id, str) or not ID_PATTERN.match(marker_id):
            errors.append(f"{label} id 只能使用英數、底線與連字號：{marker_id!r}")
        elif marker_id in seen:
            errors.append(f"{label} id 重複：{marker_id}")
        else:
            seen.add(marker_id)

        coords = marker["coords"]
        valid_coords = (
            isinstance(coords, list)
            and len(coords) == 2
            and all(isinstance(value, (int, float)) and not isinstance(value, bool) for value in coords)
        )
        if not valid_coords:
            errors.append(f"{label} coords 必須是 [緯度, 經度]：{coords!r}")
        elif not (-90 <= coords[0] <= 90 and -180 <= coords[1] <= 180):
            errors.append(f"{label} 座標超出範圍：{coords}")

        zoom = marker.get("zoom")
        if zoom is not None and not (isinstance(zoom, int) and not isinstance(zoom, bool) and 0 <= zoom <= 22):
            warnings.append(f"{label} zoom 應為 0–22 的整數，目前是 {zoom!r}")

        if isinstance(marker_id, str) and not (DETAILS_DIR / f"{marker_id}.html").is_file():
            warnings.append(f"{label} 找不到詳情頁 docs/{detail_page(marker_id)}")

    return errors, warnings


def inject_custom_map_assets(
    html_path: Path, css_path: Path, js_path: Path, map_name: str
) -> None:
    html = html_path.read_text(encoding="utf-8")
    css = css_path.read_text(encoding="utf-8").strip()
    js = js_path.read_text(encoding="utf-8").strip().replace("__MAP_NAME__", map_name)

    if "custom-map-styles" not in html:
        html = html.replace("</head>", f'<style id="custom-map-styles">\n{css}\n</style>\n</head>')

    # 放在地圖初始化 script 之後，執行時地圖物件已存在
    if "custom-map-script" not in html:
        html = html.replace("</html>", f'<script id="custom-map-script">\n{js}\n</script>\n</html>')

    html_path.write_text(html, encoding="utf-8")


UNUSED_ASSETS = (
    re.compile(r"\s*<script[^>]*bootstrap@[^>]*>\s*</script>"),
    re.compile(r"\s*<link[^>]*(?:bootstrap@|netdna\.bootstrapcdn\.com)[^>]*>"),
)

RANDOM_ID = re.compile(r"\b([a-z][a-z0-9_]*)_([0-9a-f]{32})\b")


def strip_unused_assets(html: str) -> str:
    """移除 Folium 預設載入、但這個地圖用不到的 Bootstrap 資源。"""
    for pattern in UNUSED_ASSETS:
        html = pattern.sub("", html)
    return html


def stabilize_ids(html: str) -> str:
    """把 Folium 每次產生的隨機 id 換成固定編號，讓 git diff 只反映真正的改動。"""
    counters: dict[str, int] = {}
    mapping: dict[str, str] = {}

    def replace(match: re.Match[str]) -> str:
        key = match.group(0)
        if key not in mapping:
            prefix = match.group(1)
            counters[prefix] = counters.get(prefix, 0) + 1
            mapping[key] = f"{prefix}_{counters[prefix]}"
        return mapping[key]

    return RANDOM_ID.sub(replace, html)


def generate_map(markers: list[dict[str, Any]] | None = None) -> Path:
    # 延後匯入：讓 check.py 之類的工具不必安裝 folium 也能讀資料
    import folium
    from folium.plugins import MarkerCluster

    if markers is None:
        markers = load_markers()

    m = folium.Map(
        location=[47.0, 5.0],
        zoom_start=4,
        tiles=None,  # 不用預設底圖
    )

    # 加入 Jawg.Light 樣式
    folium.TileLayer(
        tiles=TILE_URL,
        attr=TILE_ATTR,
        name="Jawg.Light",
        overlay=False,
        control=False,
    ).add_to(m)

    cluster = MarkerCluster()

    for marker in markers:
        folium.Marker(
            location=marker["coords"],
            tooltip=f'{marker["year"]} — {marker["summary"]}',
            # 彈窗只是一張小卡：真正開頁面由 map.js 監聽 popupopen 後通知母頁面
            popup=(
                f'<div class="enea-popup" data-id="{html.escape(marker["id"])}">'
                f'<span class="enea-popup-year">{html.escape(marker["year"])}</span>'
                f'<span class="enea-popup-summary">{html.escape(marker["summary"])}</span>'
                f"</div>"
            ),
            icon=folium.Icon(
                color=marker.get("color", "beige"),
                icon=marker.get("icon", "leaf"),
                prefix="fa",  # 只用頁面已載入的 FontAwesome，不載 Bootstrap glyphicons
            ),
        ).add_to(cluster)

    cluster.add_to(m)

    m.save(str(OUTPUT_PATH))
    inject_custom_map_assets(OUTPUT_PATH, MAP_CSS_PATH, MAP_JS_PATH, m.get_name())

    page = strip_unused_assets(OUTPUT_PATH.read_text(encoding="utf-8"))
    OUTPUT_PATH.write_text(stabilize_ids(page), encoding="utf-8")
    return OUTPUT_PATH


def main() -> int:
    # 少數主控台（例如被重導向到檔案）可能無法編碼罕見字元，避免因此中斷
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")

    markers = load_markers()
    errors, warnings = validate_markers(markers)

    for warning in warnings:
        print(f"[警告] {warning}")

    if errors:
        for error in errors:
            print(f"[錯誤] {error}")
        print("產圖中止：請先修正上述資料問題。")
        return 1

    output_path = generate_map(markers)
    relative = output_path.relative_to(BASE_DIR)
    print(f"地圖已生成：{relative}（{len(markers)} 個節點）")
    if warnings:
        print(f"另有 {len(warnings)} 筆警告，地圖仍已產生。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
