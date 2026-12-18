# 台大經濟 OB｜隊史數據：跨 AI 維護
目前以 GitHub `williecka/ntu-econ-ob-stats` 的 `main` 為協作來源，正式站為 https://williecka.github.io/ntu-econ-ob-stats/ 。先依序閱讀 `AGENTS.md`、`HANDOFF-CODEX.md`、本文件；沿用快照，不從零重做。
[原 ChatGPT Site](https://ntu-econ-ob-stats.williecka.chatgpt.site/) 已改為自動轉址，舊書籤可繼續使用。原週五 09:00 的 ChatGPT 任務已暫停。網站與資料只在本倉庫維護，請勿重建舊排程或下架轉址頁。

## 本機驗證與發布
標準 Python 3.11、Node.js 20，無 npm 套件、資料庫或外部 API key。在 `site/` 依序執行：
```bash
python3 -B aggregate.py ..
node verify.cjs
python3 -B verify_roster.py
```
Windows 可用 `python` / `py -3`，設定 `PYTHONUTF8=1`。公共文字資源由 `.gitattributes` 固定 LF，聚合器以 UTF-8/LF 輸出，保留自動 SHA-256 防快取版本號。
從根目錄執行 `python3 -m http.server 8080 --directory site/dist` 預覽。唯一公開根目錄為 `site/dist`。
工作流修改另跑 `python3 -B -m unittest discover -s tests -p 'test_*.py'` 與 `node --test tests/pages-artifact.test.cjs`。
推送前檢查遠端 `main`，不要覆蓋其他 AI 或排程產生的提交。推送後必須確認 Actions 部署成功與公開網址，不能只看 commit 或 artifact 上傳成功。

## 檔案
- `site/dist/`：已發布的 HTML、CSS、JS、隊徽及資料快照。可直接用靜態伺服器啟動。
- `site/aggregate.py`、`site/roster.py`、`site/reconcile_2017.py`：整併場次、球員識別、歷史例外，產生 `dist/data.js`。`asof` 及 `end` 依最新已完賽正式場次自動推算，`start` 維持 2015；自動更新首頁四個資源的 SHA-256 版本號。
- `site/refresh_roster.py`、`site/refresh_videos.py`：名單、影片更新；`site/reference/` 為現行名單快照與與 2017 歷史校核參考。
- `site/verify.cjs`、`site/verify_roster.py`：資料、介面與球員身份回歸檢查；最新球季與隊史以官方總表交叉驗證，歷史固定斷言不可弱化。
- `official.csv`、`standings.csv`、`schedule.json`、`raw/`：本隊賽事索引、官方戰績與 206 份本隊對戰原始公開戰報快照（2026-12-10 查核）。沒有把聯盟其他對戰的完整資料表、其他專案、網站平台設定與登入資料一起移轉。
- `refresh_inputs.py`：交接時新增的候選下載器；只輸出候選資料，不直接覆蓋快照；週五由隔離更新器完成驗證後才回寫。原 `collect.py` 若要用，須在專案根目錄執行；它會跳過已存在的原始戰報，不適合作為更正數據的唯一檢查。

## 驗收基準
- 2015–2026 球季，目前快照截至 2026-12-05，官方隊史已賽 205、82 勝、114 敗、9 和；2026 球季已賽 14、3 勝 11 敗 0 和。一律用聯盟場編前四碼歸季，不用曆年。
- 逐場：未開打不列入對戰計算，2026/4/11 對永春 TB 的季後賽不列，2021093 對 MIX 的棄賽以 7:0 勝、不造球員數據。2017185 使用聯盟更新後的公開戰報，不使用原本錯連，也不應退回用年度總數推估棒次。
- 球隊頁：年度由舊到新、整體總成績置底；隊伍戰績以官方總表為準，不顯示和逐場加總的差異。年度打擊／投球合計須照現有欄位的缺漏處理。
- 球員：尚未選人時不顯示個人成績。以身份合併歷史與名單、顯示最新背號，選單預設一軍並可選二軍／舊成員，排行榜只保留一、二軍；排行姓名欄和欄名列固定。季別、近三年與全部賽事，逐季／棒次／投手角色分表、全生涯總計置底、逐場區預設收合。
- 投手率值用七局制；先發第一任，後援最後一任，其他中繼；單一投手屬先發。OBP、OPS、RC 等是依戰報可用欄位的公式，四死未拆分時有適用限制。不要把缺值當零補齊或未核對就改成聯盟另一套公式。
- 影片 131 支，其中 121 支已連到場編（2026-12-18 查核）。影片有賽事、球季及來源篩選；同場多個連結歸組，僅連公開 YouTube，不重新上傳。影片與戰報快照更新日期可不同；影片出現不代表已有經核對的比分。

## 每週五 09:17（Asia/Taipei）維護
請在 [GitHub Actions 週更紀錄](https://github.com/williecka/ntu-econ-ob-stats/actions/workflows/weekly-refresh.yml) 查看每次摘要。即使本週無賽事，仍檢查戰績表、名單、影片與回歸測試。

| 台灣週五 | 執行方式 |
| --- | --- |
| 09:17 | GitHub 主排程 `17 1 * * 5`（UTC）。 |
| 10:17 | 本機 Codex 查核。若未成功且無進行中工作，僅提交一次當日日期到 `.github/weekly-request.txt`，由 main 的 push 觸發相同流程。依賴裝置及 GitHub 連線，日期檔不會單獨觸發 Pages。 |
| 13:47 | GitHub 雲端備援 `47 5 * * 5`（UTC），不依賴本機。 |

GitHub 兩個定時工作均先核對本週五 09:17 起同工作流 main 的成功 schedule 或補跑 push。已有成功時記錄 `ALREADY_VERIFIED` 和原執行連結。查詢失敗則進行完整更新檢查。手動 `workflow_dispatch` 及日期檔補跑可直接進行完整檢查。GitHub 排程可能延遲，切勿把尚未觸發當成無異動。

- YouTube 訂閱若暫時無法讀取，先重試、再查同一頻道的上傳訂閱，必要時核實公開上傳清單的頻道與最近 15 筆影片。復原後記錄 `FEED_RECOVERED`。頻道身分不符、無法驗證或其他必要來源持續失敗仍中止更新。
- `scripts/weekly_refresh.py --season 2026` 在 `.refresh-work/` 隔離副本執行候選下載、合併、名單、影片及三項回歸；所有步驟成功後才回寫限定快照檔案，保留歷史 `raw`。
- 候選摘要缺失、戰報失敗/缺連結、合併拒絕、來源非零退出碼、影片 `SOURCE_WARNING` 或任一頻道不可讀，一律阻擋整次更新並回傳失敗。即使另一來源有新資料也不發布部分更新。
- 工作流只有 `verified=true` 且有實質變動才 commit/push 和部署。所有失敗由 `failure()` 觸發 Issue；若已推送後才部署失敗，Issue 會明確區分倉庫與公開站狀態。
- 部署前 `scripts/wait_pages_artifact.cjs` 在同一次 run 確認上傳回傳的 artifact ID、名稱、大小、未過期，連續兩次可見才部署；最多 12 次、間隔 5 秒。僅重試唯讀查詢，不重試部署 POST；逾時或權限錯誤阻擋部署。
- 核對 Actions 事件、抓取、測試及發布結果。無實質異動時，`REFRESH_VERIFIED 0` 與成功摘要會保留，略過資料提交和部署。若資料已推送但部署失敗，須獨立核對部署與公開檔案，不能只看後續無異動紀錄。
- 比賽索引：https://xinheyakiugang1.surge.sh/Schedule.Json ；逐年對戰 https://xinheyakiugang1.surge.sh/ScoreCardList.html?team1=台大經濟OB&year=2026 ；戰績 https://xinheyakiugang1.surge.sh/Teamrecord.html?year=2026 。年度須隨後續正式場編擴充。
- 公開 Google Sheets CSV：例行賽表「全例行賽」A:S：1ceWrqSPofsM8E2CgIMUglkiXLQAWpQ-7ZPqWB_ahhbs；官方「戰績表」A:P：1drN5UaTSu0mxLKnFkaPogdZLuZMZu-a7XeP1bW6xUUg。逐場從正式戰報連結的原始表讀「紀錄單送出」A1:AJ55。2017185 更正表：1cekWG3OXOUdb_yCoW18kZcSBLTwZmkYdv5Pu1GXM0sI。
- 在根目錄可先試 `python -B refresh_inputs.py candidate-2026 --season 2026`。這只抓候選表及該球季已報比分的戰報，舊季更正按需指定。核對場編、隊名、正式比分、戰報兩隊、打席及出局數；候選缺資料時不要覆蓋上一版本。暫存新資料加上所有經驗證的歷史 `raw` 才可重建；不要把只含新季戰報的候選目錄直接拿去重建全站。若正式表與賽程不同步，僅接受已交叉確認的部分。確認後才以候選表更新正式快照並重新執行聚合器。
- 在 `site` 跑 `python -B refresh_roster.py`（公開 Playerlist.Json；[聯盟球員名單](https://xinheyakiugang1.surge.sh/Playerlist.html?teamId=台大經濟OB)）。背號／名單變更即使沒有賽果也要重建資料；不要用背號作身份識別或硬合併同名者。
- 在 `site` 跑 `python -B refresh_videos.py`（兩個固定頻道 https://www.youtube.com/@jimcytsai 、https://www.youtube.com/@channel-wk7bj ）。隊名、對戰標題、影片 ID、場編／日期與對手交叉核對；場次無法可靠確認則不猜配。來源失敗保留既有項目，不以錯誤當成「無新影片」。`--backfill` 僅歷史查找需要時使用。
- 任何可信新比分、名單或影片變更，都須跑回歸測試、預覽、部署和公開 URL 驗收；無實質變動不重新發布、不通知。來源短暫中斷不刪舊資料，驗證失敗不發布。
