# The Right Hand Wants.｜埃內亞的故事

把角色「埃內亞」的創作內容（時間軸事件、短篇小說、設定資料）標記在地圖上的靜態網站。
左側是世界地圖，右側是對應的文字記憶，點選地圖上的節點或右上的選單即可切換。

- 線上網址：<https://robinchi0517.github.io/enea_record/>
- 版本控制：GitHub `robinchi0517/enea_record`（`main` 分支）
- 發布方式：GitHub Pages，**只發布 `docs/` 資料夾**

---

## 1. 網站現有功能

| 功能 | 說明 |
| --- | --- |
| 雙欄主頁 | 桌機左地圖／右詳情各半；視窗小於 768px 改為上下排列（地圖 33%、詳情 67%）。兩邊都是 `<iframe>`。 |
| 互動地圖 | Leaflet + MarkerCluster，底圖為 Jawg Light。共 25 個節點，密集處會合併成紅色圈圈，點擊後展開。 |
| 節點提示 | 滑鼠移到節點顯示「年份 — 摘要」；點擊彈出「打開記憶」連結，會在右側載入該則內容。 |
| 漢堡選單 | 由 `docs/markers.json` 動態產生 25 個項目，順序即 JSON 陣列順序。點擊後：右側換頁 + 地圖 `flyTo` 到該節點（使用該筆的 `zoom`）。 |
| 詳情頁 | 每則記憶是一個獨立 HTML（`docs/details/<id>.html`），共用 `details/details.css`，可直接用網址開啟。首頁預設載入 `details/main.html`（世界觀導言）。 |
| 音樂播放器 | 右上角 ▶︎ / ⇄。使用 YouTube iframe API，清單來自 `docs/music.json`（8 首），可播放／暫停、隨機換一首，播放結束會重播同一首。播放器本身隱藏（1px）。 |
| 視覺分類 | `beige`＝主線事件、`darkgreen`+`bookmark`＝小說、`darkpurple`+`folder-close`＝資料類（如 1866 新聞、2024 公司）。 |

> 以上皆已對線上版本實測：選單 25 項、點擊後詳情 iframe 換頁、地圖飛到指定座標（例：2024/1860 → 42.272, −89.093）、音樂曲名正確載入。

---

## 2. 目錄結構

```
enea_record/
├─ app.py                  # 產圖＋驗證程式：讀 docs/markers.json，產生 docs/map.html
├─ requirements.txt        # 只有 folium
├─ readme.md               # 本文件
├─ code_note.txt           # 舊筆記（內容已過時，僅保留備查）
│
├─ docs/                   # ★ 唯一會被發布的資料夾
│  ├─ index.html           # 主頁：地圖 iframe + 詳情 iframe + 選單 + 音樂控制
│  ├─ map.html             # 由 app.py 產生，勿手改
│  ├─ markers.json         # ★ 唯一一份節點資料（產圖與選單共用同一個檔）
│  ├─ music.json           # 播放清單
│  ├─ css/map.css          # 地圖樣式「來源」，會被內嵌進 map.html
│  ├─ css/details.css      # 舊檔，目前沒有任何頁面引用
│  ├─ js/main.js           # 選單、音樂、postMessage 邏輯
│  ├─ js/map.js            # 地圖端接收 flyTo 的腳本「來源」，會被內嵌進 map.html
│  └─ details/
│     ├─ main.html         # 首頁預設載入的導言
│     ├─ details.css       # 詳情頁實際使用的樣式
│     ├─ 1644.html …       # 各則記憶（25 個節點 + main）
│     └─ 1694_1.png        # 內文插圖
│
├─ templates/index.html    # （本機殘留，已不使用）舊 Flask 主頁
└─ static/                 # （本機殘留，已不使用）舊 Flask 資源
```

**版本控制範圍：** `app.py`、`requirements.txt`、`code_note.txt`、`readme.md` 與 `docs/` 全部進版控；
`.gitignore` 只排除 `.venv/`、`__pycache__/`、編輯器設定，以及 `templates/`、`static/` 這兩個已廢棄的舊資料夾。
因此重新 clone 就能直接產圖，不會再出現「產生器只存在本機」的問題。

---

## 3. 運作原理（資料流）

```
docs/markers.json ──┬──► app.py（Folium）──► docs/map.html（含內嵌的 map.css / map.js）
                    │        └─ 產圖時驗證：欄位、座標、id 重複、詳情頁是否存在
                    └──► docs/js/main.js（選單）──► 點擊 → 詳情 iframe 換頁 + postMessage flyTo

網址規則（後端與前端共用）：id → details/<id>.html
docs/details/<id>.html ◄── 選單、以及地圖彈窗「打開記憶」
```

- 節點資料**只有一份**：`docs/markers.json`。`app.py` 直接讀它來產圖，瀏覽器也抓同一個檔。
- 詳情頁網址一律由 `id` 推導（`details/<id>.html`），`app.py` 與 `js/main.js` 用同一條規則，不會再有點擊後 404 的情況。

---

## 4. 如何更新

### 4.1 先判斷你要改什麼

| 想做的事 | 需要重跑 `app.py`？ | 需要改哪個檔案 |
| --- | --- | --- |
| 改／新增一則記憶的內文、圖片 | ❌ 不用 | `docs/details/*.html`、圖片 |
| 換音樂清單 | ❌ 不用 | `docs/music.json` |
| 新增一個地圖節點（含新的記憶頁） | ✅ 要 | `docs/markers.json` + `docs/details/<id>.html` |
| 改節點顏色／圖示／摘要／年份 | ✅ 要 | `docs/markers.json` |
| 改地圖樣式（cluster、連線顏色…） | ✅ 要 | `docs/css/map.css` |
| 改詳情頁字體、間距 | ❌ 不用 | `docs/details/details.css` |
| 改主頁版面、選單、音樂按鈕 | ❌ 不用 | `docs/index.html`、`docs/js/main.js` |

---

### 4.2 一次性環境設定（Windows PowerShell）

```powershell
# 在專案根目錄
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

之後直接呼叫 `.\.venv\Scripts\python.exe`，不必啟用虛擬環境（避開 PowerShell 執行原則問題）。
`requirements.txt` 只有 `folium`（Flask 已移除，不再需要）。

---

### 4.3 新增一則記憶（最常見的更新）

以下用 `1740` 當範例。

**步驟 1：建立詳情頁** `docs/details/1740.html`

複製一份現有頁面當模板，把內容換掉即可（`<link>` 一定要保留，路徑是相對於 `details/`）：

```html
<!DOCTYPE html>
<html lang="zh-Hant">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>1740 — 一句話標題</title>
<link rel="stylesheet" href="details.css">
</head>
<body>

<h1>1740</h1>
<h2>副標題（時間、地點、事件）</h2>

<p>內文……<br>換行請用 &lt;br&gt;。</p>

<blockquote>
引文或角色的話。
</blockquote>

</body>
</html>
```

要放圖片就把圖檔放到 `docs/details/`，用相對路徑引用：

```html
<img src="1694_1.png" alt="說明文字" style="max-width: 80%; height: auto;">
```

**步驟 2：新增節點資料**，在 `docs/markers.json` 的陣列中插入一筆（不用填網址，程式會用 `id` 推導）：

```json
{
  "id": "1740",
  "coords": [45.4408, 12.3155],
  "zoom": 14,
  "year": "1740",
  "summary": "滑鼠移上去時的一句話",
  "color": "beige",
  "icon": "leaf",
  "title": "1740 - 選單上顯示的完整標題"
}
```

> `id` 必須等於詳情頁檔名（`1740` → `details/1740.html`）。
> 檔名或路徑不一致時，`app.py` 會直接列出找不到的頁面，不會默默產生壞連結。

**步驟 3：重新產生地圖**

```powershell
# 可在任何目錄執行，程式以 app.py 的位置為基準
.\.venv\Scripts\python.exe app.py
```

正常輸出：

```
地圖已生成：docs\map.html（26 個節點）
```

如果有資料問題，會先印出訊息並中止，例如：

```
[錯誤] 第 26 筆（id=1740）coords 必須是 [緯度, 經度]：[45.44, "12.3"]
產圖中止：請先修正上述資料問題。
```

詳情頁還沒建好時只會是警告（地圖仍會產生），方便你先看位置對不對：

```
[警告] 第 26 筆（id=1740）找不到詳情頁 docs/details/1740.html
```

**步驟 4：本機預覽**（見 4.7），確認三件事：
1. 選單出現新項目
2. 點選單 → 右側開啟新頁、地圖飛到指定座標
3. 點地圖節點 → 彈窗「打開記憶」也能開啟同一頁

**步驟 5：發布**（見 4.8）

---

### 4.4 修改地圖節點的外觀

只改 `docs/markers.json` 的 `color` / `icon` / `summary` / `year`，然後重跑 `app.py`。

- `color` 可用值（Folium／Bootstrap 3 色名）：
  `red`、`blue`、`green`、`purple`、`orange`、`darkred`、`lightred`、`beige`、`darkblue`、`darkgreen`、`cadetblue`、`darkpurple`、`white`、`pink`、`lightblue`、`lightgreen`、`gray`、`black`、`lightgray`
- `icon` 是 Bootstrap 3 Glyphicon 名稱，例如：
  `leaf`、`tint`、`fire`、`hourglass`、`eye-open`、`adjust`、`italic`、`cog`、`plus-sign`、`grain`、`bookmark`、`folder-close`、`trash`、`usd`、`star`、`heart`、`music`、`envelope`、`time`
  完整清單：<https://getbootstrap.com/docs/3.4/components/#glyphicons-how-to-use>
- 沒填 `color` / `icon` 時預設是 `beige` / `leaf`。
- 圖示目前是「Glyphicon 字型」，不是 FontAwesome，不要填 `fa-xxx`。

---

### 4.5 修改地圖外觀（`docs/css/map.css`）

`docs/css/map.css` 與 `docs/js/map.js` **不會被瀏覽器直接載入**，它們是 `app.py` 的「建材」：
產生地圖時，`inject_custom_map_assets()` 會把這兩個檔案的內容內嵌進 `docs/map.html`。

所以流程是：**改 `docs/css/map.css` → 重跑 `python app.py`**。
直接改 `docs/map.html` 裡的樣式會在下次產圖時被蓋掉。

---

### 4.6 修改詳情頁樣式

詳情頁實際使用的是 **`docs/details/details.css`**（26 個頁面都是 `href="details.css"`）。
`docs/css/details.css` 是舊的殘留檔，沒有任何頁面引用它——**改錯地方不會有任何效果**。

---

### 4.7 本機預覽

用任何靜態伺服器指向 `docs/`，這樣才和 GitHub Pages 的行為一致：

```powershell
cd docs
python -m http.server 8000
```

打開 <http://localhost:8000/>。

> `app.py` 已移除 Flask，只負責「產生 map.html」，不會啟動網站；
> `templates/`、`static/` 是舊版 Flask 時期留下的本機檔案，已不再使用也不需要維護。

---

### 4.8 發布

```powershell
git add -A          # 只會加入未被 .gitignore 排除的檔案
git commit -m "新增 1740 記憶"
git push origin main
```

> 第一次提交這些 P0 調整時，`app.py`、`requirements.txt`、`code_note.txt`、`readme.md` 會一併納入版控，屬正常現象。

推送後 GitHub Pages 會自動重建（約 1 分鐘），重新整理線上網址即可。

確認事項：
- `app.py`、`requirements.txt` 已進版控，改了產生邏輯要一起 commit；`docs/` 一定要 commit。
- 如果網站沒更新，先到 repo 的 **Settings → Pages** 確認來源是 `main` 分支的 `/docs` 資料夾。
- 瀏覽器快取可能讓你看到舊版，強制重新整理（Ctrl+F5）再確認。

---

### 4.9 換音樂清單

編輯 `docs/music.json`，`id` 是 YouTube 網址 `v=` 後面的影片代碼：

```json
[
  { "id": "kOhNpCUFDNA", "title": "Love and Loss - Mattia Cupelli" }
]
```

存檔推上去就好，不用重跑 `app.py`。

---

## 5. `docs/markers.json` 欄位說明

| 欄位 | 必填 | 用途 |
| --- | --- | --- |
| `id` | ✅ | 唯一識別碼，同時決定詳情頁網址：`details/<id>.html`。只能使用英數、底線、連字號。 |
| `coords` | ✅ | `[緯度, 經度]`，數字。 |
| `title` | ✅ | 選單顯示文字。 |
| `year` | ✅ | 地圖 tooltip 的開頭，字串（可寫 `2024/1860`）。 |
| `summary` | ✅ | 地圖 tooltip 的一句話。 |
| `zoom` | 建議 | 點選單時 `flyTo` 的縮放層級；缺漏可能造成行為異常。市區 14～18、跨區移動 12。 |
| `color` | 選填 | 節點顏色，預設 `beige`。 |
| `icon` | 選填 | 節點圖示（Glyphicon 名），預設 `leaf`。 |

欄位缺漏、`id` 重複、`id` 格式錯誤、`coords` 不是兩個數字時，`app.py` 會**中止產圖並指出第幾筆**；
詳情頁不存在只會警告，地圖仍會產生。

排序：**選單與資料的順序就是陣列順序**，程式不會自動依年份排序，插入時請放在時間軸正確位置。

---

## 6. 常見錯誤與排解

| 症狀 | 原因 | 處理 |
| --- | --- | --- |
| 產圖中止並顯示「缺少欄位」 | JSON 少了必填欄位 | 依訊息補上 |
| 產圖中止並顯示「座標超出範圍」 | 緯經度寫反或打錯 | 依訊息修正 `[緯度, 經度]` |
| 產圖中止並顯示「id 重複」 | 兩個節點用了同一個 id | 改成唯一值 |
| 顯示「找不到詳情頁」警告 | `docs/details/<id>.html` 還沒建 | 補上檔案；地圖其餘部分仍可預覽 |
| 點了「打開記憶」出現 404 | `id` 和詳情頁檔名不一致 | 讓 `id` ＝ 檔名 |
| 點選單後地圖沒動 | `docs/map.html` 是舊的，或缺 `zoom` | 重跑 `app.py`；補上 `zoom` |
| 改了 `map.css` 沒變化 | 樣式是內嵌在 `map.html` 裡 | 重跑 `app.py` |
| 改了 `docs/css/details.css` 沒變化 | 詳情頁用的是 `docs/details/details.css` | 改對的那一份 |
| 手改 `map.html` 後消失 | 下次產圖整份覆寫 | 改 `map.css`／`map.js`／`app.py` |
| `app.py` 說找不到 `docs/markers.json` | 檔案被搬走或改名 | 資料檔固定放在 `docs/markers.json` |
| 音樂沒聲音 | 瀏覽器自動播放限制／YouTube 內嵌被擋 | 手動點 ▶︎；確認網路可連 YouTube |

---

## 7. 發布前檢查清單

- [ ] `docs/details/<id>.html` 存在，且 `<link rel="stylesheet" href="details.css">` 與 viewport meta 沒漏
- [ ] `docs/markers.json` 的 `id` 與檔名一致
- [ ] 已重跑 `app.py` 且沒有錯誤（有動節點時）
- [ ] 本機 `python -m http.server` 預覽：選單、彈窗、flyTo、音樂都正常
- [ ] `git status` 只包含預期的變更（`docs/`、`app.py`）
- [ ] push 後開無痕視窗確認線上版本

---

## 8. 已知限制

- 重新整理後會回到 `details/main.html` 與地圖初始視角，瀏覽狀態不會保留、也無法分享「某一則記憶」的組合連結。
- `map.html` 每次產生都會換一組隨機的 map id，整份檔案重寫，git diff 會很可觀。
- 手機版斷點已可正常生效（已補 viewport），但詳情頁字級仍是 `0.8em`，小螢幕閱讀偏小。
- `docs/css/details.css`、`templates/`、`static/` 仍是無用的舊檔案，尚未清除。
