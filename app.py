#!/usr/bin/env python3
"""產生 docs/map.html（Folium 地圖）。

用法（在任何目錄執行都可以，路徑以本檔所在位置為基準）：

    python app.py

資料來源只有一份：docs/markers.json
節點的詳情頁網址一律由 id 推導為 details/<id>.html，
前端 docs/js/main.js 也使用同一條規則，因此不會再有兩個連結來源不同步的問題。
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from typing import Any

import folium
from folium.plugins import MarkerCluster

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


def inject_custom_map_assets(html_path: Path, css_path: Path, js_path: Path) -> None:
    html = html_path.read_text(encoding="utf-8")
    css = css_path.read_text(encoding="utf-8").strip()
    js = js_path.read_text(encoding="utf-8").strip()

    if "custom-map-styles" not in html:
        html = html.replace("</head>", f'<style id="custom-map-styles">\n{css}\n</style>\n</head>')

    if "custom-map-script" not in html:
        html = html.replace("</body>", f'<script id="custom-map-script">\n{js}\n</script>\n</body>')

    html_path.write_text(html, encoding="utf-8")


def generate_map(markers: list[dict[str, Any]] | None = None) -> Path:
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
            # 網址由 id 推導，與 docs/js/main.js 使用同一條規則
            popup=f'<a href="{detail_page(marker["id"])}" target="details-frame">打開記憶</a>',
            icon=folium.Icon(
                color=marker.get("color", "beige"),
                icon=marker.get("icon", "leaf"),
            ),
        ).add_to(cluster)

    cluster.add_to(m)

    m.save(str(OUTPUT_PATH))
    inject_custom_map_assets(OUTPUT_PATH, MAP_CSS_PATH, MAP_JS_PATH)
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
