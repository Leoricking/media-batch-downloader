# 🚀 Media Batch Downloader

> 目前本機實測 Instagram v12.73；Facebook v15.14 已在工作樹但其新增 Gallery 張數保護尚待針對性實機回歸；GUI／Queue Manager／Worker 以本機實際版本為準。Threads 為實驗性整合，需安裝相依套件。IG v12.74 為另外提供的待驗收候選版，**本 README 不把它視為已驗收的安裝版本**。

Media Batch Downloader 是一套用於 Instagram / Facebook 連結預處理與批次下載的 Windows 桌面工具，另整合 Threads 公開影片下載功能（依本機實際安裝狀態）。

核心原則：

> **確保下載媒體與指定貼文一致，並驗證圖片與影片的品質及完整性。只有全部預期媒體均通過驗證，任務才會標記為 SUCCESS。**

目前版本支援大量連結匯入、URL 預處理、GUI 任務佇列、狀態分類、斷點續跑、登入 Profile、Post Account / Post Title、完整性驗證、失敗清單整理，以及 Instagram / Facebook 多引擎 recovery。

---

## 目前版本

| 元件 | 版本 | 重點 |
|---|---:|---|
| `downloader_GUI/main.py` | 本機現行版 | GUI、NO_ACCESS、狀態篩選、右鍵複製、單筆紀錄管理（以程式實際功能為準） |
| `downloader_GUI/queue_manager.py` | 本機現行版 | 任務紀錄、checkpoint、單筆成功紀錄管理及失敗分類 |
| `downloader_GUI/downloader/instagram.py` | v12.73（本機實測） | 已登入結構化 Carousel 擷取、`img_index` 身分驗證、逐張復原診斷與 JSON／PNG 失敗證據；v12.74 候選版未實機驗收 |
| `downloader_GUI/downloader/facebook.py` | v15.14（本機工作樹） | 延續 v15.13 Reel／Post 驗證；Gallery 輸出超過鎖定預期張數時保留 `RETRY`，避免假性 exact-count `SUCCESS` |
| `downloader_GUI/downloader/threads.py` | v1.0.2（以本機檔案為準） | Threads 公開影片下載路由；依賴相關 yt-dlp 擴充 |
| `downloader_GUI/worker.py` | 本機現行版 | IG／FB／Threads 路由、任務重試及冷卻 |

---

# 核心特色

## Instagram

- 支援一般 Post、Carousel、多圖、多影片與 Reels。
- 支援 `?img_index=N` 分享網址。
- 支援 Instagram 帳號主頁批次展開。
- 支援 IG Parser 專用 Chrome Persistent Profile。
- 支援登入、2FA、年齡限制、受眾限制與 authenticated fallback。
- 下載前預取 Post Account / Post Title。
- Structured media 必須驗證 target shortcode ownership。
- Carousel 必須驗證 expected / written / temp files 數量。
- Visual fallback 可偵測 pagination dot count。
- 缺少 slide 時可使用精準 `?img_index=N` 補抓。
- 不允許從推薦貼文或其他 shortcode 補數量。
- 預設拒絕 320 / 480 / 640 等低解析度或裁切縮圖；v12.49 僅對**原貼文、來源可驗證、前面張數均合格的多圖最後一張**，在結構化來源確實宣告其最佳可取得尺寸為 320×240 時，才允許保留原始位元組；不進行放大、插值或以縮圖冒充高解析度原圖。
- Reel / Video 必須通過真實 MP4 與完整性驗證。
- fragmented MP4 可使用 Range rebuild / fragment assembly recovery。
- Browser network cache 可直接寫入媒體。
- v12.40：exact media 已確認但 headless CDN 只剩 640px 或高解析 URL HTTP 403 時，改用已登入 IG Parser Profile recovery。
- v12.40：關閉 Playwright context 前會清理 response listener，降低 `CancelledError` / `TargetClosedError`。
- v12.43：明確 `img_index=N` 對應的來源身分、輸出檔案和重複內容檢查。
- v12.44–v12.47：已登入結構化 Refresh、失敗單張 Recovery、可視圖片與目標貼文 Response 恢復；未能提供有效高解析度時不得假成功。
- v12.48：保留 Instagram 簽章 CDN URL 的原始編碼，不自行生成假設性的高解析度 URL。
- v12.49：當權威結構化資料證明最後一張原生圖只有 320×240 時，採用極窄的最佳可取得尺寸例外；非一般性縮圖放行。
- v12.58：Reel 若只取得 JPG 封面，不得視為影片下載成功。
- v12.60–v12.65：加入 Fetch MP4、來源關聯、影格驗證與 MP4 Box／fMP4 分類；這些為診斷和候選驗證機制，不代表所有 Reel 已成功下載。
- v12.66–v12.68：加入 fMP4 分段、SIDX 與簽章 Byte Range 重建的嚴格驗證；來源、範圍或內容無法可靠對應時維持 `RETRY`。
- v12.69：修正匿名 Prefetch 將不可用頁面快取為 `MISSING` 並阻止正式下載的問題；未驗證結果使用 `IG_PREFETCH_UNVERIFIED`，由正式下載流程繼續判定。
- v12.70–v12.72：調整 Carousel 逐張復原的驗證策略、單步操作與診斷；實測 `DgnBRFxExEn` 仍在第 8→9 張遇到 `RETRY`。
- v12.73：逐張復原失敗時保存經遮蔽的 DOM 診斷 JSON 與本機 PNG 截圖；增加受控備援，失敗仍為 `RETRY`。同一貼文後續在 **authenticated structured extraction** 路徑直接取得 18 張並標記 `SUCCESS`，不能據此宣稱視覺逐張復原已成功。
- v12.74（候選）：只對逐張復原路徑提高畫面完整可見主圖的優先權，針對第 8→9 張舊圖仍部分可見的問題；離線測試通過，**尚未完成登入環境實機驗收**。

## Facebook

- 支援 `facebook.com/share/...`、`share/p/...`、`share/r/...`、`share/v/...`、Reel、Watch、Photo、Story / post permalink、多圖 gallery。
- 使用 FB Parser 專用 Chrome Persistent Profile。
- Share URL 會解析成 canonical post identity。
- 支援 exact post / exact photo / exact fbid / PCB identity。
- 支援 exact-fbid serialized JSON recovery。
- 防止 Facebook SPA 停在上一張照片造成錯圖。
- 多圖張數必須完整，例如 `5/5 → SUCCESS`、`4/5 → RETRY`。
- 不允許以推薦貼文、背景圖片、鄰近 post 補數量。
- zero-evidence canonical post 使用 bounded recovery，避免單筆卡十幾分鐘。
- v15.3+ 支援 exact-post structured zero-evidence recovery。
- v15.4 新增 `NO_ACCESS`：內容存在，但目前 FB Parser 登入帳號沒有觀看權限。
- Reel 保留 video integrity gate，不會把封面圖當影片成功。
- v15.6–v15.9：目標 Reel 可視播放器、播放狀態、Request / Response 分類與分段流媒體診斷。
- v15.10：在有已確認 numeric Reel ID 時，yt-dlp fallback 優先使用 `https://www.facebook.com/reel/<ID>`；仍要求身分及獨立完整影片驗證。
- v15.11–v15.13：單張 Story Response recovery、CDN 快取診斷與候選失敗原因記錄；來源／大小／身分驗證不放寬。
- v15.14：Gallery 若 `unique output > locked expected count`，不得標記為 `exact-count SUCCESS`，改保留 `RETRY`；不任意裁掉檔案。已通過離線邊界檢查，但針對此情境的 FB 實機回歸尚未完成。
- 實測參考：`https://www.facebook.com/share/18RPdnbB5e/` 的 43 張圖片，以及 `https://www.facebook.com/share/p/1CL5rhrkPa/` 的單張圖片，先前本機 Log 顯示 `SUCCESS`，應保留為回歸案例；並不代表目前所有 FB 貼文都成功。

---

## Threads（實驗性整合）

- `downloader_GUI/downloader/threads.py` 與 `worker.py` 的 Threads URL 路由屬於目前整合內容。
- 目前以可公開存取的影片為主要支援範圍；圖片及受登入／地區限制內容不可視為已驗證可下載。
- 使用前請確認 `yt-dlp` 及專案指定的 Threads 擴充套件已安裝，並使用本機實際可用的安裝腳本。
- 根目錄和 `downloader_GUI/` 若都存在 `install_threads.py`，先確認正式版本；不要不經檢查一次提交兩份。

---

# 狀態分類

| 狀態 | 說明 | 是否適合自動重試 |
|---|---|---|
| `SUCCESS` | 已成功輸出並驗證媒體 | 否 |
| `FAILED` | 一般下載失敗 | 視情況 |
| `BLOCKED` | 登入、checkpoint、challenge、平台阻擋 | 通常先處理登入問題 |
| `NO_ACCESS` | 內容存在，但目前登入帳號沒有觀看權限 | **否，應改用有權限帳號** |
| `MISSING` | 頁面不存在、404、貼文已移除 | 否 |
| `UNAVAILABLE` | 內容不可用 | 否 |
| `RETRY` | timeout、429、rate limit、暫時性媒體取得失敗 | 是 |
| `DOWNLOADING` | 正在下載 | - |
| `PENDING` | 等待處理 | - |

## NO_ACCESS 判定

`NO_ACCESS` 代表：

> 貼文存在，但 FB Parser 目前登入的 Facebook 帳號不在可觀看受眾中。

程式不會只看到「目前無法查看此內容」就直接判定 `NO_ACCESS`。需具備足夠證據：

```text
canonical post identity 已確認
+
authenticated FB Parser session
+
明確受眾 / 分享對象限制提示
+
exact media evidence = 0
```

因此：

- 網路 / CDN 暫時失敗 → `RETRY`
- 登入失效 / checkpoint / challenge → `BLOCKED`
- 404 / 真正不存在 → `MISSING` / `UNAVAILABLE`
- 內容存在但目前帳號無權限 → `NO_ACCESS`

---

# GUI 功能

目前任務表格：

```text
URL | Post Account | Post Title | 狀態 | Retry
```

狀態篩選：

```text
全部
SUCCESS
FAILED
BLOCKED
NO ACCESS
MISSING
RETRY
DOWNLOADING
```

## 上方快捷按鈕

目前保留：

```text
🚀 開始下載
🧹 清空
📂 匯入txt
🧩 預處理
📥 載入清單
📁 下載資料夾
📂 預處理output
📝 link.txt
📄 download_link.txt
🧼 清除紀錄
🌐 IG Parser
🌐 FB Parser
```

### 📝 link.txt

直接開啟：

```text
pre-processing/link.txt
```

### 📄 download_link.txt

直接開啟：

```text
pre-processing/output/download_link.txt
```

與 `📥 載入清單` 不同：

- `📄 download_link.txt`：直接用文字編輯器開檔
- `📥 載入清單`：把 download_link.txt 載入 GUI Queue

---

# 右鍵選單

目前支援：

```text
複製連結
複製選取列狀態
查看完整連結
複製目前篩選 URL
複製目前篩選 Post Title

複製 FAILED URL
複製 BLOCKED URL
複製 NO_ACCESS URL
複製 MISSING URL
複製 RETRY URL
複製全部未成功 URL

複製 FAILED Post Title
複製 NO_ACCESS Post Title
複製 MISSING Post Title
複製 RETRY Post Title
複製全部未成功 Post Title
```

「全部未成功」包含：

```text
FAILED
BLOCKED
NO_ACCESS
MISSING
UNAVAILABLE
RETRY
```

---

# 專案結構

```text
media-batch-downloader/
├─ README.md
├─ downloader_GUI/
│  ├─ main.py
│  ├─ worker.py
│  ├─ queue_manager.py
│  ├─ build.bat
│  ├─ run.bat
│  ├─ install.txt
│  ├─ cookies.txt
│  ├─ accounts.json
│  ├─ downloader/
│  │  ├─ instagram.py
│  │  ├─ facebook.py
│  │  ├─ fb_contracts.py
│  │  └─ threads.py
│  ├─ data/
│  │  ├─ chrome_ig_parser/
│  │  ├─ playwright_fb_profile/
│  │  ├─ processed_links.log
│  │  ├─ failed_links.log
│  │  ├─ retry_needed.txt
│  │  ├─ unavailable_links.txt
│  │  ├─ failed_history.log
│  │  └─ tasks_snapshot.tsv
│  ├─ downloads/
│  └─ post/
└─ pre-processing/
   ├─ link.txt
   ├─ link_sorter.py
   └─ output/
      ├─ download_link.txt
      └─ undownload_link.txt
```

---

# 安裝需求

建議：

- Windows 10 / 11
- Python 3.10+
- Chromium / Chrome
- Playwright

安裝：

```powershell
python -m pip install --upgrade pip
python -m pip install -U instaloader yt-dlp opencc-python-reimplemented requests playwright pycryptodome keyring
python -m pip install -U tkinterdnd2 pyinstaller pillow
python -m playwright install chromium
```

---

# 快速啟動

```powershell
cd downloader_GUI
python .\main.py
```

或：

```powershell
run.bat
```

---

# Parser 專用登入 Profile

## Instagram

GUI：`🌐 IG Parser`

Profile：

```text
downloader_GUI/data/chrome_ig_parser
```

第一次使用：登入 Instagram、完成 2FA / checkpoint / 年齡確認，確認目標貼文可以正常觀看後關閉 Parser Chrome，再回 GUI 執行下載。

## Facebook

GUI：`🌐 FB Parser`

Profile：

```text
downloader_GUI/data/playwright_fb_profile
```

第一次使用：登入 Facebook、完成 2FA、保持登入，手動確認目標貼文可觀看後關閉 Parser Chrome，再回 GUI 執行下載。

如果某篇貼文在 FB Parser 中就顯示受眾限制，程式可判定為 `NO_ACCESS`。

> 下載時建議先關閉手動開啟的 Parser Chrome 視窗，避免 Profile lock。

---

# cookies.txt

`cookies.txt` 目前是 Legacy / Emergency Fallback。主要登入方式為 IG / FB Parser Persistent Profile。

不要把以下內容 commit：

```text
downloader_GUI/data/chrome_ig_parser/
downloader_GUI/data/playwright_fb_profile/
downloader_GUI/cookies.txt
downloader_GUI/accounts.json
```

---

# Instagram 下載流程

```text
URL
→ shortcode identity
→ Post Account / Post Title prefetch
→ Instaloader
→ headless Playwright
→ exact visual / structured candidates
→ quality gate
→ authenticated IG Parser Profile fallback
→ media validation
→ move_files()
→ SUCCESS
```

如果 Instaloader 出現：

```text
401 Unauthorized
Please wait a few minutes before you try again
```

不代表一定失敗。v12.40 仍會繼續 Browser / Persistent Profile recovery。

例如：

```text
Instaloader 401
→ headless 找到 640x640
→ quality gate 拒絕
→ 高解析 CDN HTTP 403
→ authenticated IG Parser Profile
→ browser session/network cache 取得圖片
→ SUCCESS
```

## Carousel

- 實機案例（2026-12-08）：`https://www.instagram.com/p/DgnBRFxExEn/?img_index=8` 在 v12.73 透過已登入 IG Parser Profile 結構化擷取，Log 顯示 `count=18`、`requested=8/18` integrity accepted、TEMP 有效 18 個檔案、Worker `SUCCESS`；GUI 同批 5／5 標示 `SUCCESS`。這是**檔案數量與指定頁來源的程式驗證**，不等同逐張人工目視順序驗收。
- 此案例之前 v12.71–v12.73 的視覺逐張回復曾卡第 8→9 張；成功是走另一條結構化擷取路徑，需保留未驗證限制。
- v12.73 失敗診斷存放於 `downloader_GUI/data/ig_carousel_diagnostics/`（JSON／PNG），可能包含畫面上的私人資訊；不要提交 Git。
- shortcode 必須完全一致。
- 不可抓推薦貼文。
- 不可漏第一張或忽略 `img_index`。
- dot count 可作 expected count。
- `expected=5, output=4` 不能 SUCCESS。
- 不使用低解析度或重複內容補張數。

## Reel

必須是真實、完整 MP4。封面 JPG、fragment-only MP4、推薦 Reel 都不得假 SUCCESS。

---

# Facebook 下載流程

## Share URL

```text
share URL
→ authenticated redirect
→ canonical post
→ post identity
→ metadata
→ exact scope
→ structured payload
→ exact photo / video identity
→ download
→ completeness audit
```

## 多圖 Gallery

核心規則：

```text
expected == unique verified output
```

例如：

```text
target=5
output=5 → SUCCESS
output=4 → RETRY
output=6 → RETRY（v15.14 over-count guard）
```

不接受推薦貼文、背景圖片、avatar、comment 圖片、鄰近貼文、重複內容或不屬於 exact post identity 的 media。

## Exact fbid

v15.2+ 不只相信 SPA 畫面目前 slide，而是從 exact fbid + Facebook serialized structured payload 找該 photo identity 自己的媒體 URL。

## Zero-Evidence Recovery

某些 share URL 會出現：

```text
canonical post 成功
scoped_media=0
grid=0
links=0
plus=0
```

v15.1+ 改成 bounded recovery，v15.3+ 再加入 exact-post structured recovery。

若最後頁面明確證明是受眾權限限制，v15.4 會標記 `NO_ACCESS`，而不是 `RETRY`。

---

# 完整性與防誤判原則

1. **不假 SUCCESS**：expected 無法完整證明就 RETRY。
2. **不抓其他貼文**：recovery 必須綁 target shortcode / canonical post id / exact fbid / PCB / media identity。
3. **不拿縮圖充正式圖片**。
4. **Reel 不拿封面充影片**。
5. **不因效能優化降低完整性**：只能減少重複 scan / bounded retry / cache identity / exact target recovery。

---

# Queue / Checkpoint

成功任務寫入：

```text
data/processed_links.log
```

Instagram Profile URL 本身是展開器，不會永久 checkpoint；只有真正完成的 child Post / Reel 會寫入 checkpoint。

---

# Instagram 主頁批次下載

支援：

```text
https://www.instagram.com/<username>/
https://www.instagram.com/<username>/reels/
```

流程：掃描主頁 → 鎖定 owner.username → 收集 shortcode → 去重 → 插入目前任務後方 → 逐篇下載。

中途停止後，已完成的保留在 processed_links.log，未完成的下次掃描後補下載。

---

# 失敗紀錄

```text
data/failed_links.log
data/retry_needed.txt
data/unavailable_links.txt
data/failed_history.log
data/tasks_snapshot.tsv
```

| 檔案 | 用途 |
|---|---|
| `failed_links.log` | FAILED / BLOCKED / NO_ACCESS / MISSING / RETRY 等 |
| `retry_needed.txt` | 暫時性失敗，之後可重新嘗試 |
| `unavailable_links.txt` | MISSING / UNAVAILABLE |
| `failed_history.log` | 歷史失敗事件 |
| `tasks_snapshot.tsv` | Queue 快照 |

---

# Debug Log

## Instagram

```text
IG v12.73 pipeline active
IG authenticated structured extraction complete: count=18
IG v12.43 requested-slide integrity accepted: requested=8/18
IG Playwright 已成功寫入 18 個媒體
IG v12.73 local carousel evidence: ...
IG v12.49 verified source-native best-available
IG structured caption resolved
IG structured account resolved
IG authenticated structured extraction complete
IG persistent profile media count=
IG filtered media count=
network harvest=
IG headless 媒體未通過品質/完整性 gate
IG 啟用已登入 Chrome Profile fallback
IG Playwright 已成功寫入
TEMP 有效檔案=
IG 第 N 個影片完整 MP4 重建完成
```

## Facebook

```text
FB v15.14 gallery over-count guard
FB v15.13 integrated pipeline active
authenticated share resolved
effective target identity
canonical post exact scope
exact-fbid serialized recovery
zero-evidence gate
zero-evidence exact-post structured recovery
NO_ACCESS
strict completeness guard
unique output media count
ordered move exact-count completion
```

---

# 常見問題

## 為什麼 Facebook 顯示 NO_ACCESS？

FB Parser 已登入，目標 canonical post 也已辨識，但目前帳號沒有觀看該貼文的受眾權限。

處理方式：

1. 點 `🌐 FB Parser`
2. 確認登入的是有權限的 Facebook 帳號
3. 手動開啟目標 URL
4. 若仍顯示「目前無法查看此內容」，代表帳號本身沒有權限
5. 換有權限帳號再下載

## NO_ACCESS 和 BLOCKED？

- `NO_ACCESS`：內容存在，但目前帳號不在可觀看受眾。
- `BLOCKED`：登入 / checkpoint / challenge / 平台阻擋。

## NO_ACCESS 和 MISSING？

- `NO_ACCESS`：內容存在，只是目前帳號看不到。
- `MISSING`：內容已刪除 / 404 / 找不到。

## Instagram 401 一定是失敗嗎？

不一定。Instagram 下載流程仍可在 Instaloader GraphQL 401 時，改走 Playwright → authenticated IG Parser Profile → 驗證來源的 browser response recovery；若全部來源無效仍會回傳 `RETRY`。

## 為什麼 640×640 不直接下載？

因為 Instagram 常把 640×640 當預覽或裁切版本，程式會繼續找 structured high-res candidate / authenticated response / browser cache。

## 為什麼 `DNZeJIGMNv2` 的最後一張 320×240 可能可被接受？

此案例的第三方 SaveClip 畫面顯示前 4 張約 1440px、最後一張 320×240；v12.48 log 也顯示第 5 張實際取得的是 320×240。**第三方結果不是 Instagram 的官方原始尺寸證明。** v12.49 仍要求已登入結構化媒體欄位與同張的來源身分符合條件，才能採用「最佳可取得原始圖」例外。若結構化欄位宣告有更大版本、媒體身分不符、前面任一張未完成，或最後一張缺失，仍不得標記 `SUCCESS`。

> 已確認：v12.48 在真實環境為 4/5 且 `RETRY`。未確認：v12.49 在使用者帳號上是否能完成 5/5；不得把離線模擬視為實機驗收。

## 為什麼 Facebook 4/5 不算成功？

因為少一張就是不完整。本專案選擇 `4/5 = RETRY`，而不是假成功。

---

# 測試

```powershell
cd downloader_GUI
python -m py_compile main.py queue_manager.py worker.py downloader\instagram.py downloader\facebook.py downloader\fb_contracts.py downloader\threads.py
python .\main.py
```

---

# 版本紀錄

## 2026-12-08：IG v12.73 實機成功／FB v15.14 防假成功

### IG `DgnBRFxExEn` 18 張 Carousel

- 指定分享網址包含 `?img_index=8`；原先 v12.69–v12.73 的視覺逐張復原，多次在第 8→9 張無法驗證切換，回報 `RETRY`，沒有強行接受錯圖。
- v12.73 失敗診斷發現第 8→9 張時，舊圖已部分滑出可視區域，旁邊存在另一張圖片；此現象提示主圖選取可能需要以可視位置優先，但不能單靠座標認定完整修復。
- **後續同一 v12.73 實機成功**：`IG authenticated structured extraction complete: count=18`、`requested-slide integrity accepted: requested=8/18`、`TEMP 有效檔案=18`、`IG 多檔完成 (18 個)`，Worker 與 GUI 顯示 `SUCCESS`。
- 本次成功是已登入 Profile 的 **structured extraction**，不是 `_recover_ig_partial_carousel()` 逐張點擊修復成功的證明；尚未取得每張人工目視順序比對紀錄。
- 同批另外一筆 7 張 Carousel 與三筆 Reel 的先前測試也回報 `SUCCESS`；本次不將它延伸解釋成所有 IG 網址均可下載。

### IG v12.74（候選，未正式驗收）

- 為逐張復原主圖選取新增可視畫面優先模式，避免已滑出畫面的舊圖因高解析度評分被優先選取。
- 此候選版提供的離線模擬測試與原有回歸測試通過，但**尚無此 18 張貼文在 v12.74 Windows 已登入環境完整下載的 Log**；因此本 README 的實機已驗證版仍標示 v12.73。

### FB v15.14

- 相簿鎖定張數為 N 時，若實際得到超過 N 個唯一輸出，不再以 `>=N` 當作完整成功；維持 `RETRY` 等待目標範圍確認。
- 已確認程式差異與離線檢查；仍需 FB 實際多圖案例驗收。此處不宣稱 FB 所有相簿已修正。

---

## 2026-12-06 版本文件更新（IG v12.69 / FB v15.13）

### Instagram v12.69 — Prefetch 假性 MISSING

- 重現網址：`https://www.instagram.com/reels/DgkcdPGyNUO/`，內部可正規化成 `/reel/DgkcdPGyNUO/`。
- 舊流程：匿名 Headless Prefetch 偵測到不可用畫面，即寫入 `MISSING` 快取，後續正式下載尚未驗證便直接結束。
- 新流程：此類 Prefetch 結果改為 `IG_PREFETCH_UNVERIFIED`，清除舊快取，交由正式下載程序判斷；有充分證據時仍可回報真正的 `MISSING`。
- 先前已執行的離線測試：`py_compile`、Prefetch 假性 MISSING、Byte Range 8 組與 fMP4 重建 7 組；**未完成該 Reel 的 Windows 登入環境真實下載驗收**。

### Instagram Reel／CDP 尚待驗收

- Palau 長格式 Reel 曾出現 `Fetch MP4` 可捕捉，但影片來源身分或 fMP4 分段不足以重建的 `RETRY`；不能將封面 JPG 當作成功。
- IG Parser Chrome 的 CDP 附加曾持續逾時；v12.69 未宣稱修復 CDP 連線。
- 只有目標 Reel 完整且可播放、來源正確、檔案驗證通過，才能標記 `SUCCESS`。

### Facebook v15.13 與 Threads

- 保留 FB v15.13 的來源身分、Gallery 張數與圖片／影片完整性驗證，不因 IG 修改而更動。
- Threads 公開影片路由已整合；擴充套件與現場下載仍以使用者環境驗收為準。

---

## 2026-11 Documented Update（下載器 v12.49 / v15.10）

### Instagram v12.49

- 針對已登入結構化來源可驗證的最後一張 `320×240` 圖片新增嚴格的 best-available 判定。
- 保留其他圖片的品質 Gate、目標 shortcode 歸屬、圖序、SHA-256 重複檢查與全數輸出驗證。
- 相關真實案例：`DNZeJIGMNv2`（5 張），截至 v12.48 實測仍只有 4/5；v12.49 尚未經真實網站下載確認。

### Instagram v12.48 / v12.47 / v12.46 / v12.45 / v12.44 / v12.43

- v12.48：保留 CDN 簽章 URL 位元組，不自行變造尺寸 URL。
- v12.47：原貼文頁面 Response 擷取與 Snapshot `Sessions_Encrypted` 排除。
- v12.46：已登入 Chromium 原生圖片傳輸恢復。
- v12.45：目標帖文可視圖片來源比對。
- v12.44：失敗子圖片之精準 Refresh；保留已完成圖片。
- v12.43：指定 `img_index` 的來源/輸出完整性檢查。

### Facebook v15.10

- 還原已曾成功的 canonical Reel URL 作為 yt-dlp 的第一順位，保留新版完整性與身分驗證。
- 延續 v15.9 Network Response 分類、v15.4 NO_ACCESS 及多圖保護。
- 對指定 Reel 的新版實機下載尚未完成驗收。

## 2026-11 Earlier Integrated Release

### GUI v12.24

- 新增 `NO ACCESS` 篩選。
- 新增 NO_ACCESS URL / Post Title 右鍵複製。
- 「全部未成功」包含 NO_ACCESS。
- 保留 `📝 link.txt`、`📄 download_link.txt`、Post Account、Post Title、FAILED / MISSING / RETRY copy、IG Parser、FB Parser。
- downloader 修正不再任意更動 UI 配置。

### queue_manager v12.12

- 新增 `NO_ACCESS` failure / terminal status。
- `NO_ACCESS` 可寫入 failed log、篩選、複製與統計。
- 保留 checkpoint、RETRY、MISSING、BLOCKED、UNAVAILABLE、Profile batch queue。

### Facebook v15.4

- 新增 authenticated audience restriction / permission detection。
- 明確受眾限制改判 `NO_ACCESS`，不再一律 `RETRY`。
- 判定要求 canonical post + authenticated session + permission evidence + zero exact media。
- 保留 v15.3 exact-post structured recovery、v15.2 exact-fbid serialized recovery、strict completeness guard 與 Reel integrity。

### Facebook v15.3

- zero-evidence canonical post 新增 exact-post structured recovery。
- listener cleanup，降低 TargetClosedError / CancelledError。

### Facebook v15.2

- exact fbid 使用 serialized identity object recovery，避免 SPA URL 切換後仍取到上一張圖片。

### Facebook v15.1

- Zero-Evidence Fast Exit，避免單一 share URL 卡十幾分鐘。

### Facebook v15.0

- Exact fbid persist + bounded exact-PCB recovery。

### Instagram v12.40

- authenticated transport recovery。
- headless exact media 全被 quality / HTTP 403 擋下時改走已登入 IG Parser Profile。
- Playwright response listener cleanup。
- 保留 v12.39 transport recovery、v12.38 no-orphan synchronous task、v12.37 exact visual high-res recovery。

### GUI v12.23

- 恢復 FAILED / MISSING / RETRY / 未成功右鍵複製。
- 恢復 Post Title 名單複製。
- 修正五欄表格 status / retry index。

### GUI v12.22

- 恢復 `📝 link.txt` 與 `📄 download_link.txt`。

---

# 開發原則

1. **最新完整版本是唯一基準。**
2. 不用舊檔覆蓋最新版。
3. 正式交付不提供 patch，提供完整可覆蓋檔。
4. 修 bug 採最小必要修改。
5. 已正常功能不得因新功能消失。
6. downloader 修改不應任意改 GUI。
7. 每版至少執行 syntax compile。
8. 核心 UI / filters / shortcuts / integrity gate 做回歸檢查。
9. Facebook / Instagram 都以「不假成功」高於「強行下載成功」。

---

# Git Commit / Push（保護現有功能）

- **先下載本次更新後的完整 `README.md` 到 repository 根目錄**。不可將只有幾十行的 `README_UPDATE.md` 覆蓋正式 README。
- 使用下方直接可貼入 PowerShell 的 Git 命令；只加入 `README.md`，不使用 `.ps1`，也不執行 `git add .`。
- `README_v12.69_update_backup.md`、`*.bak`、Parser Chrome Profile、Cookie、下載媒體與尚未審查的兩份 `install_threads.py`／`tests/` 均不自動提交。
- Commit 前應先確認目前程式版號與本 README 相符，執行 `git diff --check`，並確認遠端更新後再 Push；不強制推送。
- 語法測試並非真實 IG／FB 下載驗收，對應真實案例仍應另外執行回歸。

```powershell
cd C:\Users\Rossi\Documents\Claude\media-batch-downloader
git status
git add -- README.md
git diff --cached --check
git diff --cached --stat
git commit -m "docs: document IG v12.73 validation and FB v15.14 guard"
git push origin main
git status
```

若 `git diff --cached --check` 出錯或遠端已有新 Commit，請先處理後再提交或推送。

---
