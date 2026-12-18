# AGENTS.md — 台大經濟 OB｜隊史數據 (`williecka/ntu-econ-ob-stats`)

本檔提供 Codex 接手維護本專案時必須遵守的架構、規則、驗證指令與安全邊界。詳細移轉背景見 `HANDOFF-CODEX.md` 與 `README.md`。

## 1. 專案概覽與技術棧
- **性質**：純靜態球隊戰報與隊史數據網站（標準 Python 3.11 + Node.js 18/20，無 npm 套件、無資料庫、無 API key）。
- **正式發佈根目錄**：`site/dist/`（**切勿**將專案根目錄發佈為公開網站）。
- **公開網址**：`https://williecka.github.io/ntu-econ-ob-stats/`
- **GitHub 倉庫**：`https://github.com/williecka/ntu-econ-ob-stats`（Public，`main` 分支）
- **舊網址（Sites v29，僅轉址）**：`https://ntu-econ-ob-stats.williecka.chatgpt.site/`。保留入口與權限。原週五 09:00 的 ChatGPT 任務已暫停，勿恢復或重建。所有資料與前端只維護 GitHub 版本。

## 2. 必跑建置與回歸測試指令
任何資料、腳本或前端修改後，**必須**在 `site/` 目錄執行並全數通過：

```bash
cd site
python3 -B aggregate.py ..
node verify.cjs
python3 -B verify_roster.py
```

本機預覽：
```bash
python3 -m http.server 8080 --directory site/dist
```

## 3. 不可破壞的核心業務規則（Invariants）
1. **跨年歸季**：一律依聯盟場編前四碼（`official.csv` 欄 A）歸季，絕不依比賽曆年歸季；收錄起點為 `2015` 球季，`end` 與 `asof` 由 `site/aggregate.py` 依最新已完賽場次自動推算。
2. **歷史例外與排除**：
   - 未開打場次（無有效比分）不列入計算。
   - `2026-04-11` 對 `永春TB`（17:10）為季後賽，保留在原始輸入但**絕不發佈**。
   - `2021093`（`2021-05-15` 對 `MIX`）為對手棄賽，以 `7:0` 獲勝計算且**不造球員數據**。
   - `2017185` 使用更正後的官方戰報（`1cekWG3OXOUdb_yCoW18kZcSBLTwZmkYdv5Pu1GXM0sI`），不可退回錯連戰報或年度差額回推。
3. **球隊戰績與缺值**：
   - 球隊戰績以官方總表（`standings.csv`）為準，不顯示逐場與總表差異；年度由舊到新、隊史總成績置底。
   - **絕不將缺值當零補齊**，亦不可未經確認改用聯盟另一套進階公式；OBP / OPS / RC 依戰報可用欄位計算並保留缺漏標示。
4. **球員識別與排行**：
   - 以姓名與聯盟代碼（`roster.py` / `site/reference/ntu-econ-roster.json`）合併身份，**不用背號作身份識別，不硬合併同名者**。
   - 球員分析未選人時不顯示個人成績；選單預設一軍、可勾選二軍／舊成員；排行榜僅保留一、二軍且固定姓名欄與欄名列。
5. **投手統計規則**：
   - 投手率值一律採**七局制**（ERA / RA7 / K7 / FREE7 / H7）。
   - 角色依戰報順序判定：第一任為先發、最後一任為後援、其餘為中繼；單一投手屬先發。
6. **比賽影片規則**：
   - 僅收錄兩個公開 YouTube 頻道（`channel-wk7bj` 新和野球聯盟、`jimcytsai` Jim's Baseball Channel），只連公開 YouTube，不重新上傳。
   - 無法可靠確認場編者不猜配；來源失敗時保留既有 `site/dist/videos.js`，不可清空舊紀錄。
7. **防快取版本號**：
   - `site/aggregate.py` 會在產出 `dist/data.js` 後，自動為 `site/dist/index.html` 內的 `style.css`、`data.js`、`videos.js`、`app.js` 寫入 8 碼 SHA-256 查詢參數（`?v=<hash>`）。請保留此機制，勿手動硬寫版本號。

## 4. 自動化工作流與安全邊界
- `.github/workflows/deploy-pages.yml`：`push` 到 `main` 時執行 `aggregate.py` + `verify.cjs` + `verify_roster.py`，全部通過才只發佈 `site/dist`。
- `.github/workflows/weekly-refresh.yml`：每週五 09:17（`Asia/Taipei`，UTC `17 1 * * 5`）自動執行：
  1. `scripts/weekly_refresh.py` 在隔離副本調用 `refresh_inputs.py` 抓候選表與當年已完賽戰報至暫存目錄（不直接覆蓋）。
  2. 僅在 `failed == 0` 時呼叫 `auto_merge_candidate.py` 做防縮水／雙抬頭驗證並合併實際異動（保留所有歷史 `raw/*.csv`）。
  3. 執行 `site/refresh_roster.py` 與 `site/refresh_videos.py`。非零退出碼、影片 SOURCE_WARNING 或任一頻道不可讀均失敗，不回寫、不推送、不部署任何部分更新。
  4. 在隔離副本執行 `aggregate.py`、`verify.cjs`、`verify_roster.py`；全部通過後才回寫限定快照。
  5. 全部通過且有實質檔案變動時，才自動 commit/push 至 `main` 並直接部署 GitHub Pages；若失敗或候選遭拒，則保留舊站不動並自動開立 GitHub Issue 告警。
- **未經使用者明確確認前**：不可刪除歷史 `raw/*.csv`、不可修改或下架轉址入口、不可重新啟用原站週更、不可弱化 `verify.cjs` 的歷史規則斷言。

## 5. 工作流維護驗證
- 除三項既有命令外，修改更新/部署流程必跑 `python3 -B -m unittest discover -s tests -p 'test_*.py'` 與 `node --test tests/pages-artifact.test.cjs`。
- `.refresh-work/` 僅暫存，不可提交或公開。歷史 raw 不刪除，生成資料只在通過完整驗證後回寫。
- 兩個工作流上傳後都必須等待同 run 指定 artifact 可見，才單次執行 deploy-pages；不得盲目重送部署 POST。
- 所有週更失敗透過 failure() 告警；部署失敗時倉庫可能已推送，告警不可宣稱所有狀態均未改動。
- 公開文字資源固定 UTF-8/LF，保留依內容產生的 ?v=，不可手動硬寫。

## 6. 週更排程驗收
- 每週五台灣時間 09:17 主排程、13:47 雲端備援。兩者使用同一工作流，`scripts/weekly_due.py` 核對本週五 09:17 起 main 的自動成功紀錄。延遲的排程可略過重複更新，摘要須提供先前成功紀錄。
- 10:17 已設本機 Codex 長期檢查，勿重建。當日漏跑或失敗且無待執行工作時，僅更新 `.github/weekly-request.txt` 的日期觸發一次補跑。不改工作流或資料。該檔案的 main push 會立即執行完整週更，勿在一般修改時順手改動。手動維護仍可用 workflow_dispatch。
- 沒有比賽也要保留 Actions 紀錄。無實質變動必須看到 `REFRESH_VERIFIED 0` 和成功摘要，略過資料提交與部署。失敗或沒有紀錄都不可當作「沒有新資料」。歷史與驗收見 HANDOFF-CODEX.md。
