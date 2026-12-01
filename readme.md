# The Right Hand Wants.｜埃內亞的故事

把角色「埃內亞」的創作內容（時間軸事件、短篇小說、設定資料）標記在地圖上的靜態網站。
左側是世界地圖，右側是對應的文字記憶，點選地圖上的節點或右上的選單即可切換。

- 線上網址：<https://robinchi0517.github.io/enea_record/>
- 版本控制：GitHub `robinchi0517/enea_record`（`main` 分支）
- 發布方式：GitHub Pages，**只發布 `docs/` 資料夾**

## 指令一覽

| 目的 | 指令 |
| --- | --- |
| 全部重建（內文 + 地圖） | `python build.py` |
| 只重建詳情頁 | `python build.py --pages` |
| 只重建地圖 | `python build.py --map` 或 `python app.py` |
| 檢查資料與產物是否一致 | `python check.py` |
| 本機預覽 | `python -m http.server --directory docs 8000` |

---

## 1. 網站現有功能

| 功能 | 說明 |
| --- | --- |
| 雙欄主頁 | 桌機左地圖／右詳情各半；視窗小於 768px 改為上下排列（地圖 33%、詳情 67%）。兩邊都是 `<iframe>`。 |
| 互動地圖 | Leaflet + MarkerCluster，底圖為 Jawg Light。共 25 個節點，密集處會合併成紅色圈圈，點擊後展開。 |
| 節點提示 | **點一下節點就直接在右側開啟該則內容**；同時短暫彈出「年份／摘要」小卡，約 1 秒後自動收起。滑鼠移過去不會再跳標籤。 |
| 漢堡選單 | 由 `docs/markers.json` 動態產生 25 個項目，順序即 JSON 陣列順序。深色面板、最高佔右側區域一半。點擊後：右側換頁 + 地圖 `flyTo` 到該節點（使用該筆的 `zoom`）。 |
| 詳情頁 | 內容寫在 `content/*.md`，由 `build.py` 產生成 `docs/details/<id>.html`，共用 `details/details.css`，可直接用網址開啟。首頁預設載入 `details/main.html`（世界觀導言）。 |
| 音樂播放器 | 右上角是曲目下拉選單 + ▶︎。使用 YouTube iframe API，清單來自 `docs/music.json`（8 首），選曲即播放、可暫停，播放結束會重播同一首。播放器本身隱藏（1px）。 |
| 網址狀態 | 每一則記憶都有自己的網址（`…/#/1728`）：可重新整理、可加到書籤、可直接分享、瀏覽器上一頁／下一頁都能用。 |
| 載入與錯誤提示 | 切換記憶時顯示「載入中…」；載入失敗或逾時會顯示提示與「回到故事開頭」按鈕。`docs/404.html` 是自訂的找不到頁面。 |
| 社群分享 | 具備 Open Graph／Twitter Card 標籤、`og:image` 分享圖、favicon 與 `description`，分享到社群會顯示標題與縮圖。 |
| 視覺分類 | `beige`＝主線事件、`darkgreen`+`bookmark`＝小說、`darkpurple`+`folder`＝資料類（如 1866 新聞、2024 公司）。 |

---

## 2. 目錄結構

```
enea_record/
├─ build.py                 # ★ 建置入口：Markdown → 詳情頁，並呼叫 app.py 產地圖
├─ app.py                   # 地圖產生器（Folium），也可單獨執行
├─ check.py                 # 一致性檢查（不修改檔案），可接到 CI 或 push 前手動跑
├─ requirements.txt         # folium、markdown（皆鎖版本）
├─ readme.md
├─ content/                 # ★ 內文來源（Markdown）
│  ├─ main.md               # 首頁導言
│  ├─ 1644.md …             # 各則記憶，檔名 = 節點 id
│
├─ templates/
│  └─ detail.html           # 詳情頁版面模板（title / description / canonical 等）
│
└─ docs/                    # ★ 唯一會被發布的資料夾
   ├─ index.html            # 主頁：地圖 iframe + 詳情 iframe + 選單 + 音樂控制
   ├─ 404.html              # GitHub Pages 的找不到頁面
   ├─ map.html              # app.py 產生，勿手改
   ├─ markers.json          # 唯一一份節點資料
   ├─ music.json            # 播放清單
   ├─ favicon.svg           # 網站圖示（向量）
   ├─ favicon-32.png        # 網站圖示（PNG 備援）
   ├─ apple-touch-icon.png  # iOS 主畫面圖示
   ├─ assets/og-image.png   # 社群分享縮圖（1200×630）
   ├─ css/map.css           # 地圖樣式「來源」，會被內嵌進 map.html
   ├─ js/main.js            # 選單、音樂、hash 狀態、載入提示
   ├─ js/map.js             # 地圖端接收 flyTo 的腳本「來源」，會被內嵌進 map.html
   └─ details/
      ├─ details.css        # 詳情頁樣式
      ├─ 1644.html …        # build.py 產生，勿手改
      └─ 1694_1.webp        # 內文插圖（WebP）
```

**版控範圍：** `build.py`、`app.py`、`requirements.txt`、`content/`、`templates/`、`docs/` 全部進版控。
`docs/details/*.html` 與 `docs/map.html` 雖然是產物，但因為 GitHub Pages 直接讀 `docs/`，所以也要 commit。

---

## 3. 運作原理（資料流）

```
content/*.md ──┐
               ├─ build.py ──► docs/details/*.html   （套 templates/detail.html）
templates/ ────┘

docs/markers.json ──► app.py（Folium）──► docs/map.html
                                          └─ 內嵌 css/map.css、js/map.js

docs/markers.json ──► docs/js/main.js ──► 選單、flyTo
```

- 節點資料**只有一份**：`docs/markers.json`，產圖與前端選單共用。
- 詳情頁網址一律由 `id` 推導（`details/<id>.html`），`app.py` 與 `js/main.js` 用同一條規則。
- 網址狀態記在 hash（`#/1728`），由 `js/main.js` 讀寫；iframe 內頁面會帶 `<meta name="enea-page">`，用來判斷目前顯示的是哪一則記憶。
- `map.html` 的節點 id 已固定化（每次產出結果相同），所以 git diff 只會反映真正的改動。

---

## 4. 如何更新

### 4.1 先判斷你要改什麼

| 想做的事 | 檔案 | 要跑 build？ |
| --- | --- | --- |
| 改內文、標題、加圖片 | `content/<id>.md` | ✅ `python build.py`（或 `--pages`） |
| 改詳情頁版面／字體 | `templates/detail.html`、`docs/details/details.css` | ✅ `--pages`（改 CSS 不用重建，直接推） |
| 新增一個地圖節點 | `content/<id>.md` + `docs/markers.json` | ✅ `python build.py` |
| 改節點顏色／圖示／年份／摘要 | `docs/markers.json` | ✅ `--map` |
| 改地圖樣式（cluster、連線顏色…） | `docs/css/map.css` | ✅ `--map` |
| 換音樂清單 | `docs/music.json` | ❌ 直接推 |
| 改主頁版面、選單、音樂按鈕 | `docs/index.html`、`docs/js/main.js` | ❌ 直接推 |
| 改詳情頁樣式 | `docs/details/details.css` | ❌ 直接推 |

---

### 4.2 一次性環境設定（Windows PowerShell）

```powershell
# 在專案根目錄
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

之後直接呼叫 `.\.venv\Scripts\python.exe`，不必啟用虛擬環境（避開 PowerShell 執行原則問題）。
`requirements.txt` 只有兩個套件：`folium`（產地圖）與 `markdown`（產詳情頁），版本都已鎖定。

---

### 4.3 新增一則記憶

以下用 `1740` 當範例。

**步驟 1：建立內文** `content/1740.md`

```markdown
---
title: 1740 — 義大利，威尼斯。
---

# 1740

## 副標題（時間、地點、事件）

　　這是段落。段落之間空一行。

　　同一個段落內要換行，
　　就直接換行（每一個換行都會變成 <br>）。

> 引文或角色的話。
> 第二行引文。
```

- 最上面 `---` 區塊是 front matter，`title` 會變成瀏覽器分頁標題，**必填**。
- 選填 `description:` 可以自訂社群分享與搜尋結果的摘要；沒寫的話會自動取正文第一段（最多 90 字）。
- 行首的兩個全形空格（`　　`）就是段首縮排，會被完整保留。

**步驟 2：新增節點資料**，在 `docs/markers.json` 的陣列中插入一筆（不用填網址，程式用 `id` 推導）：

```json
{
  "id": "1740",
  "coords": [45.4408, 12.3155],
  "zoom": 14,
  "year": "1740",
  "summary": "點擊後在彈窗卡片顯示的一句話",
  "color": "beige",
  "icon": "leaf",
  "title": "1740 - 選單上顯示的完整標題"
}
```

> `id` 必須等於內容檔名（`1740` → `content/1740.md` → `docs/details/1740.html`）。

**步驟 3：重建**

```powershell
python build.py
```

正常輸出：

```
詳情頁已生成：26 頁
地圖已生成：docs\map.html（26 個節點）
```

有資料問題時會直接講第幾筆、哪個欄位，例如：

```
[錯誤] 節點 1740 找不到 content/1740.md
產圖中止：請先補上缺少的內容檔。
```

**步驟 4：本機預覽**（見 4.8），確認三件事：
1. 選單出現新項目
2. 點選單 → 右側開啟新頁、地圖飛到指定座標
3. 點地圖節點 → 一次點擊就直接開啟同一頁（不會停在彈窗）

**步驟 5：發布**（見 4.9）

---

### 4.4 修改內文

只改 `content/<id>.md`，然後 `python build.py --pages`。

**不要直接改 `docs/details/*.html`**——那是產物，下次建置就會被覆蓋。

Markdown 支援的寫法（本站在用的子集）：

| 寫法 | 結果 |
| --- | --- |
| `# 標題` / `## 標題` / `### 標題` | 一級／二級／三級標題 |
| 空一行 | 分段 |
| 單一換行 | 換行（`<br>`） |
| `**粗體**` | 粗體 |
| `*斜體*` | 斜體 |
| `> 引文` | 引言區塊（可多行） |
| `- 項目` | 清單 |
| `---` | 分隔線 |
| `![說明](圖片.webp)` | 圖片，圖檔放 `docs/details/` |
| `[文字](https://…)` | 連結 |
| 行首 `　　`（全形空格） | 段首縮排，會被保留 |

內文若要出現字面上的 `*`，請寫 `\*`。

**分享某一則記憶**：每一則記憶都有自己的網址，例如 `https://robinchi0517.github.io/enea_record/#/1728`。
在選單上按右鍵「複製連結網址」即可取得。使用者打開這個網址時，會直接載入該則內容並把地圖移到對應位置。

---

### 4.5 修改地圖節點的外觀

只改 `docs/markers.json` 的 `color` / `icon` / `summary` / `year`，然後 `python build.py --map`。

- `color` 可用值（Bootstrap 3 色名）：
  `red`、`blue`、`green`、`purple`、`orange`、`darkred`、`lightred`、`beige`、`darkblue`、`darkgreen`、`cadetblue`、`darkpurple`、`white`、`pink`、`lightblue`、`lightgreen`、`gray`、`black`、`lightgray`
- `icon` 是 **FontAwesome 6** 圖示名稱（不用加 `fa-` 前綴）。
  目前用到的：`leaf`、`droplet`、`fire`、`hourglass`、`eye`、`circle-half-stroke`、`italic`、`gear`、`plus`、`seedling`、`bookmark`、`folder`、`trash-can`、`dollar-sign`
  其他常用：`star`、`heart`、`music`、`envelope`、`clock`、`book`、`skull`、`moon`
  完整清單：<https://fontawesome.com/search?o=r&m=free>
- 沒填 `color` / `icon` 時預設是 `beige` / `leaf`。

舊的 Bootstrap Glyphicon 已全面換成 FontAwesome（原本要另外載入 Bootstrap 3 的圖示字型，現已移除）：

| 舊 glyphicon | 現在 FontAwesome |
| --- | --- |
| `leaf` | `leaf` |
| `tint` | `droplet` |
| `fire` | `fire` |
| `hourglass` | `hourglass` |
| `eye-open` | `eye` |
| `adjust` | `circle-half-stroke` |
| `italic` | `italic` |
| `cog` | `gear` |
| `plus-sign` | `plus` |
| `grain` | `seedling` |
| `bookmark` | `bookmark` |
| `folder-close` | `folder` |
| `trash` | `trash-can` |
| `usd` | `dollar-sign` |

---

### 4.6 修改地圖外觀（`docs/css/map.css`、`docs/js/map.js`）

這兩個檔**不會被瀏覽器直接載入**，它們是 `app.py` 的「建材」：
產圖時會把內容內嵌進 `docs/map.html`（`map.js` 裡的 `__MAP_NAME__` 會被換成 Folium 實際的變數名稱）。

所以流程是：**改 `docs/css/map.css` 或 `docs/js/map.js` → `python build.py --map`**。
直接改 `docs/map.html` 會在下次產圖時被蓋掉。

---

### 4.7 修改詳情頁樣式

詳情頁樣式集中在 **`docs/details/details.css`**，改完直接推，不需要重建。
版面結構（HTML 骨架）在 `templates/detail.html`，改完要 `python build.py --pages`。

---

### 4.8 本機預覽

用任何靜態伺服器指向 `docs/`，這樣才和 GitHub Pages 的行為一致：

```powershell
python -m http.server --directory docs 8000
```

打開 <http://localhost:8000/>。

> `python build.py` 只產生檔案、不會啟動網站。

---

### 4.9 發布

```powershell
python check.py     # 先確認沒有漏掉的建置或壞連結
git add -A          # 只會加入未被 .gitignore 排除的檔案
git commit -m "新增 1740 記憶"
git push origin main
```

推送後 GitHub Pages 會自動重建（約 1 分鐘），重新整理線上網址即可。

確認事項：
- 改了 `content/` 一定要連 `docs/details/*.html` 一起 commit（產物要進版控，Pages 才看得到）。
- 如果網站沒更新，先到 repo 的 **Settings → Pages** 確認來源是 `main` 分支的 `/docs` 資料夾。
- 瀏覽器快取可能讓你看到舊版，強制重新整理（Ctrl+F5）再確認。

---

### 4.10 換音樂清單

編輯 `docs/music.json`，`id` 是 YouTube 網址 `v=` 後面的影片代碼：

```json
[
  { "id": "kOhNpCUFDNA", "title": "Love and Loss - Mattia Cupelli" }
]
```

存檔推上去就好，不用重建。右上角的下拉選單會在載入時自動長出這些曲目，順序就是陣列順序；選了就會播。

---

### 4.11 檢查資料與產物（`python check.py`）

`check.py` 是唯讀檢查，不會修改任何檔案；有錯誤時回傳 1，可以接到 CI 或 push 前手動執行。

```powershell
python check.py
```

正常輸出：

```
檢查通過：25 個節點、0 個警告
```

有問題時：

```
[錯誤] 節點 1740 找不到 content/1740.md
[警告] content/1750.md 沒有對應的地圖節點
檢查失敗：1 個錯誤、1 個警告
```

它會檢查：

| 範圍 | 內容 |
| --- | --- |
| `docs/markers.json` | JSON 格式、必填欄位、id 格式與重複、座標範圍、色名是否合法 |
| `content/` | 每個節點都有 `.md`、front matter 有 `title`、有沒有孤兒內容 |
| `docs/details/` | 每個節點都有產物、`enea-page` 標記正確、標題與 `.md` 一致（抓「忘記重建」） |
| `docs/map.html` | 每個節點都有彈窗資料（`data-id`）、`popupopen` 處理存在、沒有殘留隨機 id、沒有多餘的 CDN |
| 站內連結 | 所有 `href`／`src` 的相對路徑都指向存在的檔案 |
| 其他資源 | `music.json`、favicon、`og-image.png`、`404.html`、首頁 meta |

建議每次 push 前固定跑一次，可以把「忘記重建」「刪圖沒改路徑」這類問題擋下來。

---

## 5. `docs/markers.json` 欄位說明

| 欄位 | 必填 | 用途 |
| --- | --- | --- |
| `id` | ✅ | 唯一識別碼，同時決定內容檔與網址：`content/<id>.md` → `details/<id>.html`。只能使用英數、底線、連字號。 |
| `coords` | ✅ | `[緯度, 經度]`，數字。 |
| `title` | ✅ | 選單顯示文字。 |
| `year` | ✅ | 點擊後彈窗卡片的年份，字串（可寫 `2024/1860`）。 |
| `summary` | ✅ | 點擊後彈窗卡片的一句話。 |
| `zoom` | 建議 | 點選單時 `flyTo` 的縮放層級。市區 14～18、跨區移動 12。 |
| `color` | 選填 | 節點顏色，預設 `beige`。 |
| `icon` | 選填 | FontAwesome 圖示名，預設 `leaf`。 |

欄位缺漏、`id` 重複、`id` 格式錯誤、`coords` 不是兩個數字時，`app.py` 會**中止產圖並指出第幾筆**。

排序：**選單與資料的順序就是陣列順序**，程式不會自動依年份排序，插入時請放在時間軸正確位置。

---

## 6. 常見錯誤與排解

| 症狀 | 原因 | 處理 |
| --- | --- | --- |
| `ModuleNotFoundError: markdown` | 沒安裝套件 | `pip install -r requirements.txt` |
| 「節點 X 找不到 content/X.md」 | 加了 markers 但沒寫內文 | 補上 `content/<id>.md` |
| 「第 N 筆缺少欄位／座標錯誤／id 重複」 | markers.json 有問題 | 依訊息修正 |
| 「content/X.md 沒有對應的地圖節點」 | 寫了內文但沒加節點 | 補上 markers.json，或忽略（只是提示） |
| 「docs/details/X.html 沒有對應的 content」 | 舊產物沒清 | 確認無用後刪除，或補回 `content/X.md` |
| 改了 md 但網頁沒變 | 忘了建置 | `python build.py --pages` |
| 改了 `map.css` 沒變化 | 樣式是內嵌在 `map.html` 裡 | `python build.py --map` |
| 內文縮排不見 | 手動把行首全形空格刪掉了 | 保留每段開頭的 `　　` |
| 段落被拆成兩段 | 段落中間空了一行 | 段落內換行不要空行 |
| 「標題與 content 不一致」 | 改了內文沒重建 | `python build.py --pages` |
| 「連到不存在的檔案」 | 圖片改名或刪除，但 md 還指著舊檔 | 修正 md 的路徑，再重建 |
| 畫面一直停在「載入中…」 | 詳情頁載入失敗或逾時 | 按「回到故事開頭」重試，或檢查 `docs/details/<id>.html` 是否存在 |
| 分享出去的連結打開是首頁 | 網址沒有帶 `#/id` | 從選單項目右鍵「複製連結網址」 |
| 音樂沒聲音 | 瀏覽器自動播放限制／YouTube 內嵌被擋 | 手動點 ▶︎；確認網路可連 YouTube |

---

## 7. 發布前檢查清單

- [ ] `content/<id>.md` 存在且 front matter 有 `title`
- [ ] `docs/markers.json` 的 `id` 與檔名一致
- [ ] 已跑 `python build.py` 且沒有錯誤
- [ ] `docs/details/<id>.html` 有跟著更新
- [ ] `python check.py` 通過（0 個錯誤）
- [ ] 本機預覽：選單、hash 網址、載入提示、彈窗、flyTo、音樂都正常
- [ ] `git status` 只包含預期的變更
- [ ] push 後開無痕視窗確認線上版本

---

## 8. 已知限制

- 詳情頁字級仍是 `0.8em`（約 12.8px），小螢幕閱讀偏小。
- Markdown 只支援第 4.4 節列出的子集；表格、程式碼區塊等語法不會被正確解析。
- `map.html` 是產物，任何手動修改都會在下次建置時消失。
- 音樂依賴 YouTube 內嵌，某些網路環境或地區可能無法播放。
- 社群平台會快取 `og:image`；換了分享圖之後，舊連結的縮圖可能過一陣子才更新。
