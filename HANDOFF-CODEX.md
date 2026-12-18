# 台大經濟 OB｜隊史數據：Codex 交接文件

- **最近更新**：2026-12-18 加入週更備援與無異動紀錄，修復 YouTube 訂閱失敗處理（時間均為 Asia/Taipei）
- **新站公開網址（GitHub Pages）**：https://williecka.github.io/ntu-econ-ob-stats/
- **GitHub 倉庫**：https://github.com/williecka/ntu-econ-ob-stats （Public，`main` 分支）
- **舊書籤入口（ChatGPT Sites v29）**：https://ntu-econ-ob-stats.williecka.chatgpt.site/
- **維護範圍**：GitHub Pages 是唯一正式站。保留舊網址與原有公開閱讀、編輯權限。未經擁有者另行確認，請勿修改或下架轉址頁、重新啟用舊排程或發布舊版資料。

## 目前狀態與轉址驗收

- 擁有者已確認切換。原站最後一個完整資料版本為 v28，保留供復原。比對兩站 205 場、129 部影片，只有 `asof` 不同。GitHub 顯示最後完賽日 2026-12-05。
- 原 Sites 專案 v29 使用獨立的 `out/` 目錄。首頁以 `location.replace` 自動前往正式站，另有 HTML 自動轉址及手動連結。舊版 `dist/` 僅供歷史參考。GitHub Pages 仍只發布 `site/dist/`。
- 已用 Chrome 從舊網址進入 GitHub，確認顯示隊史總成績。兩站回應正常，四個公開資源的雜湊與建置一致。
- 已在 ChatGPT 網頁版的「已排程」核對原站網址與專案識別碼，暫停「每週更新台大經濟 OB 戰績」（週五 09:00），操作選項已變為「繼續」。Sites 關聯清單未顯示此任務，日後如需查核請以網頁版為準。
- 12/18 的單次驗收已結束並移除。每週五改由 09:17 GitHub 主排程、10:17 本機 Codex 檢查與 13:47 GitHub 雲端備援共同維護。已建立長期檢查，勿重建。下方較早的操作紀錄僅供追溯。

---

## 1. 已完成之移轉與升級項目

本專案由原 ChatGPT Sites 版本 27（基準日 2026-12-03）完整還原至 GitHub Pages，未從零重做，並完成以下強化：

1. **完整還原與本機／線上核對**
   - 原始快照以 `python3 -B aggregate.py ..` 重建，`dist/data.js` 位元組完全一致；`node verify.cjs` 與 `python3 -B verify_roster.py` 全數通過。
   - 已唯讀核對原站 6 個分頁、隊徽、戰績總表與篩選行為，確認新站呈現一致。
2. **併入 2026 球季第 14 場已核對戰報（`2026017`）**
   - 場次：`2026/12/5`（中正A），台大經濟OB（先攻）`1 : 14` 負於 永春TB。
   - 原始戰報：`raw/1-wXI0cJqm8T2kmJLyq-Ot8unIRIk2YT4eWU2WU5GBM8.csv`（打擊 25 PA / 21 AB / 3 H / 1 R；投球 6.0 IP / 14 R / 7 ER；0 筆異常旗標）。
   - 更新後基準：
     - **頁首基準日**：`截至 2026-12-05`
     - **2026 球季官方戰績**：已賽 14、3 勝 11 敗 0 和（勝率 21.43%、勝差 9、平均失分 10.214、平均得分 8.857）
     - **隊史總成績（2015–2026）**：已賽 205、82 勝、114 敗、9 和
3. **影片同步驗證通過**
   - 已於 GitHub Actions 實測外部來源，兩個 YouTube 頻道（`league`、`jim`）皆為 `reachable True`。
   - PR #1 已於 `main` 合併，影片總數由 119 支更新至 **129 支**（已對應場編 **119 支**，未確認 10 支）。
4. **升級為「每週五 09:00（台灣時間）安全全自動更新」**
   - 新增 `auto_merge_candidate.py`：驗證候選 `official.csv`、`standings.csv`、`schedule.json` 不縮水且表頭相符、新戰報具完整雙隊抬頭，且忽略純換行符差異，僅合併實質異動、絕不刪除歷史 `raw/*.csv`。
   - 更新 `site/aggregate.py`：
     - `asof` 自動取最新已完賽場次日期、`end` 自動隨最新正式場編年度擴充（跨入 2027 自動生效）。
     - 自動為 `site/dist/index.html` 的 `style.css`、`data.js`、`videos.js`、`app.js` 加上 8 碼 SHA-256 防快取參數（`?v=<hash>`）。
   - 更新 `site/verify.cjs`：完整保留所有歷史規則斷言（2015–2025、2017185、2021093、2026-04-11 排除、2026136、七局制、缺值、角色拆分、名單與影片檢查），並將最新進行中球季與隊史總場數改為與 `league` 官方總表交叉驗證且不得低於歷史基線（`>= 204` 場、`2026 >= 13` 場）。
   - 新增 `.github/workflows/deploy-pages.yml`、`.github/workflows/weekly-refresh.yml`、`.gitignore`。
   - 註：`weekly-refresh.yml` 在 `GITHUB_TOKEN` push 到 `main` 後直接於同一個 job 執行 `actions/deploy-pages@v4`，避免 `GITHUB_TOKEN` push 不觸發 `on: push` 導致網站未更新的問題。

---

## 2. 專案重要檔案對照

| 路徑 | 用途 |
| :--- | :--- |
| `AGENTS.md` | Codex 自動載入的開發規則、測試指令與安全邊界 |
| `README.md` | 原始交接規格、外部資料來源 URL 與驗收基準 |
| `refresh_inputs.py` | 抓取聯盟賽程、公開 Google Sheets CSV 與指定年度已完賽戰報至候選目錄 |
| `auto_merge_candidate.py` | 驗證並安全合併候選目錄至正式快照（只增改、不刪歷史） |
| `site/aggregate.py` | 整併資料產出 `site/dist/data.js`，並自動更新 `site/dist/index.html` 的 `?v=<hash>` |
| `site/roster.py` / `site/refresh_roster.py` | 球員身份識別與聯盟公開名單（`Playerlist.Json`）同步 |
| `site/refresh_videos.py` | 抓取雙 YouTube 頻道公開影片並更新 `site/dist/videos.js` |
| `site/reconcile_2017.py` | 2017185 更正戰報還原邏輯 |
| `site/verify.cjs` / `site/verify_roster.py` | 資料、介面、公式、影片與球員身份回歸測試 |
| `site/dist/` | **唯一公開發佈目錄**（HTML / CSS / JS / `team-logo.png`） |
| `.github/workflows/deploy-pages.yml` | `main` 異動時跑回歸測試並發佈 `site/dist` 到 GitHub Pages |
| `.github/workflows/weekly-refresh.yml` | 每週五台灣時間 09:17（UTC `17 1 * * 5`）自動抓資料、驗證，有實質異動時提交與部署 |

---

## 3. 外部資料來源與維運風險

- **聯盟賽程／名單**：`https://xinheyakiugang1.surge.sh/Schedule.Json`、`Playerlist.Json`
- **公開 Google Sheets**：
  - 全例行賽（`A:S`）：`1ceWrqSPofsM8E2CgIMUglkiXLQAWpQ-7ZPqWB_ahhbs`
  - 官方戰績表（`A:P`）：`1drN5UaTSu0mxLKnFkaPogdZLuZMZu-a7XeP1bW6xUUg`
  - 2017185 更正表：`1cekWG3OXOUdb_yCoW18kZcSBLTwZmkYdv5Pu1GXM0sI`
- **YouTube 頻道**：`https://www.youtube.com/@channel-wk7bj`、`https://www.youtube.com/@jimcytsai`
- **已知維運注意事項**：
  1. **GitHub Actions 60 天閒置暫停機制**：休賽季若連續 60 天無新 commit，排程會自動暫停；開季前須至 Actions 頁面手動點 **Enable workflow**。
  2. **YouTube 限流風險**：若雲端 IP 短暫遭 YouTube 限流，`refresh_videos.py` 會印出 `SOURCE_WARNING` 並保留既有 `videos.js`，不會刪除舊片。
  3. **聯盟表單與賽程不同步**：若當週有戰報抓取失敗（`failed > 0`）或候選驗證失敗，`weekly-refresh.yml` 會略過合併、保留原站並開立 GitHub Issue 通知。

---

## 4. 2026-12-10 Codex 修正

- 新增隔離更新器 `scripts/weekly_refresh.py`。候選遭拒、來源錯誤/警告、頻道不可讀或回歸失敗皆以非零退出碼阻擋整次更新，原始快照保持；成功後才回寫列明的檔案，不刪歷史 raw。
- 週更 commit 必須同時符合整體 success 與 verified=true。告警統一由 failure() 觸發，包含來源、回歸、push、artifact 與部署錯誤；Issue 不再錯稱「推送後部署失敗」時倉庫也完全未變更。
- 先前 run 48085124598 的 artifact 上傳 finalized 後，deploy-pages 緊接著查詢為 0 筆。此症狀符合官方 issue https://github.com/actions/deploy-pages/issues/451 所述可見性延遲，但不能僅憑日誌定論服務端根因。
- 兩條部署路徑加入有界的同 run artifact ID 確認：兩次可見才執行部署，讀取需 actions:read。只重試唯讀查詢，不重試可能已送出的部署 POST。最終部署仍以 Actions 與公開網址實測為準。
- 新增失敗注入測試（來源錯誤、候選不完整、合併拒絕、影片警告、回歸失敗均不回寫），以及 artifact 延遲/錯誤/重複/過期測試；兩條工作流都執行。
- `.gitattributes` 固定公開文字資源 LF，aggregate 明確輸出 UTF-8/LF，避免 Windows 與 Linux 換行造成防快取雜湊漂移。
- README 同步到 205 場、129 影片及現行全自動流程；統計規則與既有 verify.cjs 未弱化。
- 原 ChatGPT Site 與舊排程未修改。首次真實排程尚待以下驗收。

### 本次修正驗收紀錄（2026-12-10）
- 程式提交：`4b04ee72cf25c9a92554fe3e49466556961c0670`。
- GitHub Actions [run 48533229535](https://github.com/williecka/ntu-econ-ob-stats/actions/runs/48533229535) 全部成功：流程測試、三項既有回歸、指定 artifact 等待與 Pages 部署。
- 公開首頁與四個資源均 HTTP 200 且逐位元組等於本機建置；版本雜湊為 style.css `3589d21d`、data.js `ba7d70e7`、videos.js `1b18bc4e`、app.js `248a2fca`。由聚合器計算，不可照抄硬寫。
- 獨立副本實際抓取目前來源：`CANDIDATE_ONLY 207 12 207 14 0`、`INPUTS_UNCHANGED`、`ROSTER_UNCHANGED`；league / jim 均 reachable True、無 SOURCE_WARNING；`VIDEOS_UNCHANGED total 129 new 0 matched 119`。三項回歸通過，最終 `REFRESH_VERIFIED 0`，沒有把探測副本資料推送。
- 本機測試含 13 種失敗注入與成功回寫情境、4 組 artifact 測試。兩份工作流 YAML 語法已檢查。
- 這證明本次 push 部署及目前來源的無異動流程可用，尚不能代替明天真正的 schedule 觸發與 GitHub runner 外部來源驗收。

## 2026-12-11 排程調整與驗收

- 原訂 09:00 的自動執行至 11:00 無紀錄，Codex 單次驗收已結束並移除。工作流當時在預設分支 `main` 且為啟用狀態。GitHub 公開紀錄不足以確定原因。
- 正式排程移至每週五 09:17（Asia/Taipei），避開整點。當日暫時加入 11:43 的排程測試，至 12:03 無自動執行紀錄，已移除該時段。工作流現在會在日誌列出事件類型及對應 cron。
- 以 GitHub runner [手動跑完週更](https://github.com/williecka/ntu-econ-ob-stats/actions/runs/48710474121)。14 份當季戰報零失敗，名單與兩個 YouTube 頻道正常，三項回歸及流程測試通過，結果為 `REFRESH_VERIFIED 0`，因此略過發布。
- 12/18 後續追查見下一節。請區分排程預定時間、實際建立時間和執行結果。

## 2026-12-18 週更修復與實測

- 09:17 的[原排程](https://github.com/williecka/ntu-econ-ob-stats/actions/runs/50241775278)至 14:39:51 才建立，日誌為 `Trigger: schedule, schedule: 17 1 * * 5`。14 份戰報零失敗，兩頻道 Atom 均回傳 503，週更中止，[Issue #2](https://github.com/williecka/ntu-econ-ob-stats/issues/2) 建立，無部分發布。GitHub 未提供本次延遲原因。12/11 則查無排程執行紀錄。
- `04e5426` 增加定時備援、外部補跑和逐次摘要。修復 Atom 迭代器讀完後遺失記錄，暫時性網路錯誤可有限重試，備援仍須驗證同一頻道。持續失敗或資料不可信仍整批阻擋。原有三項回歸、9 個 Python 測試及 4 個 Node 測試通過。
- 19:26 [以日期檔觸發補跑](https://github.com/williecka/ntu-econ-ob-stats/actions/runs/50285535719)，14 份戰報零失敗，名單不變，雙頻道可讀。提交 `7d1e17c` 更正官方排名 18 至 19，新增兩部舊賽事影片（2024020、2025142）。隊史仍為 205 場，影片 131 支，121 支有場編。確認 artifact 17220348798 及 Pages 成功，公開首頁和四個資源逐位元組符合建置。
- 19:29 [無異動再驗](https://github.com/williecka/ntu-econ-ob-stats/actions/runs/50285947812) 以日期檔加上一次性 recheck 註記，確認 `REFRESH_VERIFIED 0`、摘要成功、略過資料提交與部署。兩次實測皆為外部 push，尚待下一週驗收固定時間與自動去重。
- 當週的補跑檔只有 `.github/weekly-request.txt`，由本機 Codex 檢查 main 最新 SHA 及當日紀錄後以當天台灣日期覆寫。不得強推。此 push 不觸發獨立 Pages 工作流。兩個 GitHub 排程會以 `scripts/weekly_due.py` 檢查先前自動成功紀錄，能略過遲到的重複工作。無論有無新比賽，都要核對完成的 Actions 紀錄。

## 5. 待辦與下一步（Codex 接續清單）

1. **驗收 2026-12-25 新流程**。10:17 的 Codex 長期備援將檢查當日執行，若漏跑或失敗則在確認沒有排隊中或執行中任務後補跑一次。13:47 的雲端備援獨立於本機，即使本機離線仍由 GitHub 排程。若先前已推送、部署卻失敗，應檢查 Pages，不能以無變動證明網站已更新。
2. **（可選）列出 PR #1 新增的 10 支影片明細**：若擁有者仍需查看，可在 `main` 執行 `git show 7f8b507 -- site/dist/videos.js` 整理清單。
3. **舊書籤驗收**：確認舊網址仍能自動前往 GitHub Pages，保留轉址入口，勿另建資料更新任務。
4. **跨入 2027 球季前檢核**：`weekly-refresh.yml` 已設定自動取台灣時間當年作為 `--season`，跨年首次跑完時建議確認 `2026` 季末補賽（若有跨年補賽，歸季規則仍以場編前四碼為準）是否需手動補指定 `--season 2026` 執行一次 `workflow_dispatch`。

### 每週驗收
1. 記錄 main 的事件、實際時間及 SHA。遇到 `ALREADY_VERIFIED` 要追到該次成功執行。
2. 候選零失敗且無缺連結；名單成功、影片無 SOURCE_WARNING 且兩頻道 reachable True；三項回歸及流程測試全過。
3. 有變動才產生 bot commit，歷史 raw 無刪除；只上傳 site/dist，指定 artifact 可見，部署成功。
4. 公開首頁四個 ?v= 必須等於各公開資源 SHA-256 前八碼，資料與部署產物一致。
5. 無變動時不推送、不部署；失敗時檢查 Issue 與實際主分支/公開站狀態，不以整體綠燈或沒有 Issue 代替來源核對。
6. GitHub 定時執行看 `schedule` 與 cron，外部補跑看 `push` 與日期檔提交，手動操作為 `workflow_dispatch`。
