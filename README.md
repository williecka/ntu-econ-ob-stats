# 台大經濟 OB｜隊史數據：Gemini 交接
基準：2026-12-08（台灣時間），ChatGPT Sites 公開版本 27。原站 https://ntu-econ-ob-stats.williecka.chatgpt.site ，知道網址的人可查看，維護權限由原站擁有者掌握。這份可攜副本沒有改動原站、分享設定或排程。

## 先重現、再移轉
1. 解壓後，將整個 `ntu-econ-ob-gemini-handoff` 目錄交給 Gemini 的「匯入程式碼 → 上傳資料夾」，不是請它只看原網址重做。這是標準 Python 3 與 Node.js 專案，不需要 npm、資料庫、API key 或原站憑證。Gemini 檔案說明：https://support.google.com/gemini/answer/14903178
2. 切換到 `site`，執行 `python -B aggregate.py ..`、`node verify.cjs`、`python -B verify_roster.py`，用 `python -m http.server 8080 --directory dist` 預覽，再開 http://localhost:8080/ 。Windows 亦可用 `py -3` 替代 `python`。靜態網站發佈根目錄是 `site/dist`，不要把本專案根目錄設成公開網站。
3. 部署到自己有編輯權的靜態主機，讓持網址者能瀏覽。Gemini 是協助維護程式，並不接收原 ChatGPT Site 的網址、所有權、登入憑證或更新工作。先在新網址核對內容、手機版、分享設定、排程均正常，再決定是否改發新網址與停止原排程。

## 檔案
- `site/dist/`：已發布的 HTML、CSS、JS、隊徽及資料快照。可直接用靜態伺服器啟動。
- `site/aggregate.py`、`site/roster.py`、`site/reconcile_2017.py`：整併場次、球員識別、歷史例外，產生 `dist/data.js`。聚合器目前的 `asof` 與 `start,end` 寫在檔中；新增可信內容再更新。
- `site/refresh_roster.py`、`site/refresh_videos.py`：名單、影片更新；`site/reference/` 為現行名單快照與與 2017 歷史校核參考。
- `site/verify.cjs`、`site/verify_roster.py`：資料、介面與球員身份回歸檢查；有可信新增場次時才更新最新季別的固定預期，保留歷史規則測試。
- `official.csv`、`standings.csv`、`schedule.json`、`raw/`：本隊賽事索引、官方戰績與 205 份本隊對戰原始公開戰報快照。沒有把聯盟其他對戰的完整資料表、其他專案、網站平台設定與登入資料一起移轉。
- `refresh_inputs.py`：交接時新增的候選下載器；只輸出另一份資料作人工核對，不覆蓋快照。原 `collect.py` 若要用，須在專案根目錄執行；它會跳過已存在的原始戰報，不適合作為更正數據的唯一檢查。

## 驗收基準
- 2015–2026 球季，官方隊史戰績已賽 204、82 勝、113 敗、9 和。一律用聯盟場編前四碼歸季，不用曆年。
- 逐場：未開打不列入對戰計算，2026/4/11 對永春 TB 的季後賽不列，2021093 對 MIX 的棄賽以 7:0 勝、不造球員數據。2017185 使用聯盟更新後的公開戰報，不使用原本錯連，也不應退回用年度總數推估棒次。
- 球隊頁：年度由舊到新、整體總成績置底；隊伍戰績以官方總表為準，不顯示和逐場加總的差異。年度打擊／投球合計須照現有欄位的缺漏處理。
- 球員：尚未選人時不顯示個人成績。以身份合併歷史與名單、顯示最新背號，選單預設一軍並可選二軍／舊成員，排行榜只保留一、二軍；排行姓名欄和欄名列固定。季別、近三年與全部賽事，逐季／棒次／投手角色分表、全生涯總計置底、逐場區預設收合。
- 投手率值用七局制；先發第一任，後援最後一任，其他中繼；單一投手屬先發。OBP、OPS、RC 等是依戰報可用欄位的公式，四死未拆分時有適用限制。不要把缺值當零補齊或未核對就改成聯盟另一套公式。
- 影片 119 支，其中 107 支已連到場編。影片有賽事、球季及來源篩選；同場多個連結歸組，僅連公開 YouTube，不重新上傳。影片與戰報快照更新日期可不同；影片出現不代表已有經核對的比分。

## 每週五 09:00（Asia/Taipei）維護
原排程在 ChatGPT，接手應在新的主機／自己的排程環境重建；可將工作設定在同一週五時區。一般週四聯盟會更新。
- 比賽索引：https://xinheyakiugang1.surge.sh/Schedule.Json ；逐年對戰 https://xinheyakiugang1.surge.sh/ScoreCardList.html?team1=台大經濟OB&year=2026 ；戰績 https://xinheyakiugang1.surge.sh/Teamrecord.html?year=2026 。年度須隨後續正式場編擴充。
- 公開 Google Sheets CSV：例行賽表「全例行賽」A:S：1ceWrqSPofsM8E2CgIMUglkiXLQAWpQ-7ZPqWB_ahhbs；官方「戰績表」A:P：1drN5UaTSu0mxLKnFkaPogdZLuZMZu-a7XeP1bW6xUUg。逐場從正式戰報連結的原始表讀「紀錄單送出」A1:AJ55。2017185 更正表：1cekWG3OXOUdb_yCoW18kZcSBLTwZmkYdv5Pu1GXM0sI。
- 在根目錄可先試 `python -B refresh_inputs.py candidate-2026 --season 2026`。這只抓候選表及該球季已報比分的戰報，舊季更正按需指定。核對場編、隊名、正式比分、戰報兩隊、打席及出局數；候選缺資料時不要覆蓋上一版本。暫存新資料加上所有經驗證的歷史 `raw` 才可重建；不要把只含新季戰報的候選目錄直接拿去重建全站。若正式表與賽程不同步，僅接受已交叉確認的部分。確認後才以候選表更新正式快照並重新執行聚合器。
- 在 `site` 跑 `python -B refresh_roster.py`（公開 Playerlist.Json；[聯盟球員名單](https://xinheyakiugang1.surge.sh/Playerlist.html?teamId=台大經濟OB)）。背號／名單變更即使沒有賽果也要重建資料；不要用背號作身份識別或硬合併同名者。
- 在 `site` 跑 `python -B refresh_videos.py`（兩個固定頻道 https://www.youtube.com/@jimcytsai 、https://www.youtube.com/@channel-wk7bj ）。隊名、對戰標題、影片 ID、場編／日期與對手交叉核對；場次無法可靠確認則不猜配。來源失敗保留既有項目，不以錯誤當成「無新影片」。`--backfill` 僅歷史查找需要時使用。
- 任何可信新比分、名單或影片變更，都須跑回歸測試、預覽、部署和公開 URL 驗收；無實質變動不重新發布、不通知。來源短暫中斷不刪舊資料，驗證失敗不發布。
