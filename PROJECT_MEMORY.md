# KM DEV developer handoff memory

Baseline date: 2026-10-14. Branch: codex/km-dev-handoff-20261014.
Read README.md and docs/handoff/PATTY_DEVELOPMENT_HANDOFF.md first.
Source comes from the latest DGX first-party working tree plus deployed DEV Control source; source-origins.json and source-manifest.json provide hashes and provenance.
Focused integration/Human OIDC/binding suite: 240 passed in the new public-base test build. Disabled API sandbox rebuilt from an empty database: health ok, integrationEnabled=false, worker not started.
Processing timestamps.startedAt fix is included in this source; it remains undeployed in the existing DGX runtime. Failed timestamps.failedAt stays a separately authorized follow-up.
Existing live same-v3 job is Completed; preserve historical callback failures and never re-resume or resend it to validate new source.
This branch contains no live credentials, runtime data or model cache. Build/development readiness is not Production release or whole Phase 1 acceptance. Read validation.json for exact build/test coverage.
The original DGX working tree/runtime was not changed by this isolated handoff. Credentials are supplied through external protected files, never committed.

## 2026-10-16：WiFi 知識專區版面移植與 TEST／DA40 完成驗收

使用者最後確認 WiFi 專區應沿用 `https://61.216.9.52:3030/chat-v2.html` 的深色網格、薄荷綠／青色與半透明卡片風格，而不是 localhost 8766 的淺色參考風格。在 branch `codex/cross-search-source-credentials-20261015` 完成 `/wifi8/` SPA；`chat-v2.html` 只將原 WiFi 入口改為同頁導向 `#/overview`，其畫面、WebSocket、搜尋與其他專區行為不變。

LLM 說明與結論：

- SPA 用單一設定表產生導覽，完成 overview、documents、AI Agent、jobs，串接文件分頁／篩選、目前／歷史版本、metadata、chunks、版本關係、BM25＋向量 RRF、Agent 引用／tool trace／stop reason 與具權限匯入。其他六頁明確標示「功能待移植」，無假資料或誤觸動作；舊 `/wifi8-import.html` 導向 `#/jobs`。
- 新增 session-protected overview、documents/detail/chunks、search、jobs API，保留 status、agent、packages 與 job detail；有長度／分頁／回傳量限制，不接受任意 SQL／path／collection，上傳 UI 以目前帳號權限判定。真實瀏覽器發現的 stale hash render 競態已用 render token 修正。
- Tests：WiFi import/search/agent/routes `24 passed`；JS syntax 與 diff check PASS。TEST Webwright 全綠：503／368／135／31,395、ELR 文件、detail/chunks/versions、NPCA 混合搜尋、Agent 與 5 引用、jobs、佔位頁、其他專區回歸、390/760/1024/1440 無溢位，console error/failed request 皆 0。DA40 job `wifi8-import-20261016T062515Z-282e90db` 已完成並切換 current：503 documents、368 current、94,528 segments、31,395/31,395 ready，active job none；DA40 獨立 Webwright overview 與 ELR Agent PASS。
- Source commits：`b67c223`、`98a01fc`、`2eee1ef`。TEST image ID `sha256:43efcaa708f...`，DA40 `sha256:01b62b8adfdb...`；runtime route SHA `c2ba0c5fc067...`。靜態使用 hash CSS/JS 並與 source SHA 一致。原 workers/Nginx 保持 running，Production 未修改。詳細 source/runtime/備份/回復記錄見 `docs/handoff/WIFI8_WORKSPACE_20261016.md`；evidence 位於 `/home/da40_ai_gb10/.km-control/wifi8-deploy-20261016/`。

最終狀態：**WiFi 知識專區已在 KM DEV TEST 與 DA40 完成版面、功能、部署與驗收；Production 未觸及。**

## 2026-10-14 canonical contract adoption source checkpoint

User authorized the exact CSIT-System commit 3a9ae52f04625aeee5fd01e7a3565f5972fc9122 as the only current Integration v1 wire authority, requested all listed drift fixes, KM DEV deployment, deployed-runtime deterministic offline verification, integration disabled, and no new Live E2E. Remote identity spark-7546/da40_ai_gb10 and clean branch baseline b3aa002556c7905e3d91691420dbcdc7b7f19ba1 were confirmed. No password is retained.

Four exact schemas were fetched from the pinned raw commit; SHA-256/byte parity passed. Source now uses UUID types, required nullable reference number/name, positive sizeBytes, a single production callback builder with Failed.failedAt=last_error_at, a six-column nullable migration, principal_type=service defaults, a canonical schema test suite, valid UUID fixtures, legacy/current contract labels, push-triggered CI gate, and an offline verifier module packaged into the API image. Final complete isolated suite passed 261 tests plus the packaged offline verifier. The real DEV API is still the old image sha256:396b9c03... with KM_CSIT_ENABLED=false and healthy; worker image sha256:da1178eb... is OFF. Real KM Control DB public.km_csit_ingestion_jobs has one Completed job; six lineage columns are NOT NULL. No new job, callback, Live E2E, or DEV deployment has occurred yet. Next: source commit/push/CI, then controlled DB migration/API+stopped worker image deployment with rollback evidence and actual runtime offline verification.

## 2026-10-14：KM ↔ CSIT Integration v1 canonical contract adoption 與 KM DEV 部署完成

使用者指定 CSIT-System commit `3a9ae52f04625aeee5fd01e7a3565f5972fc9122` 的 `contracts/csit-km-integration-v1/` 四份 JSON Schema 為唯一 current Integration v1 wire authority，要求修正全部列出的 drift、CI hard gate、full tests、DEV 部署與實際 runtime code deterministic offline verification；integration 必須 disabled，不能執行新 Live E2E。SSH 使用者 `da40_ai_gb10`，主機 `spark-7546`，使用者本次提供密碼驗證；密碼未寫入任何檔案或記憶。

LLM 說明與結論：
1. 在隔離 checkout `/home/da40_ai_gb10/.km-control/patty-dev-handoff-20261014/source` 的 `codex/km-dev-handoff-20261014` branch，從 baseline `b3aa002556c7905e3d91691420dbcdc7b7f19ba1` 完成 source。四份 schema 直接從 CSIT 固定 commit 取得，保留原始位元組；`UPSTREAM.json` 記錄 repository/commit/path/四份 SHA-256。sync script 對固定 commit 原件做 byte/hash parity，四份 PASS，不使用 latest/main。
2. IngestionRequest 的 eventId/documentId/project.id/case.id/task.id 改為 Pydantic UUID，JSON dump 是 UUID string；Reference number/name 是 required nullable，允許空字串；Document.sizeBytes 最小 1，原有 filename/path/MIME 安全驗證保留。六個內部 lineage `*_code`/`*_name` 欄位透過正式 migration 改為 nullable；wire 仍為 `number`。測試證明 null 從 schema/model validation 經 repository 到 request_payload 和 lineage 均原樣保存。
3. 新增唯一 `build_callback_payload`，實際 Repository._outbox 與 tests 共用。Processing 維持 `updatedAt`/`startedAt`，Completed 維持 `updatedAt`/`completedAt`，Failed 改為 `updatedAt`/真實 `last_error_at` 的 `failedAt` 並帶 error.code/message。移除先前期待缺少 failedAt 的錯誤測試。Shared Identity 預設只修 `principal_type=service`，未改 credential、client 註冊、scope、audience 或 token endpoint。舊 Manifest contract 檔案與路徑保留並明確標示 LEGACY；current tests/CI 不引用它。
4. Source code commit `bbc6039a142a8359fe7a3361deb7e715e12092f2` 已推送至指定 branch。完整隔離 CSIT v1/Human OIDC/Binding/相關 KM regression **261 passed**，packaged offline verifier PASS；GitHub push CI run `https://github.com/kyocarlos/knowledge-base-agent-source/actions/runs/38524774749` success。交接 source manifest 420 files 在 code commit 通過；本次最終文檔與記憶更新後再刷新驗證。
5. 由該 source commit 建立 API image `sha256:1555da50b77c7609cb82d9d8246c2a029689deabae677227698105fb5c001d84` 與 worker image `sha256:57157596cc082146e0c30730ae65d7edf99d264afe054a4f1c30bd1255aa05d9`，皆有 image revision label。兩個 image 在 `--network none` 的 offline verifier PASS。DEV metadata DB `km_control.public` 已套用六欄 nullable migration，原有 1 Completed job 與 callbacks Delivered 1/Failed 3 均保留不變。
6. 實際 DEV API container `fb635e28c242f58a14b49cad058e99878df4ced57c3f8745c2fd4a3d4859c68e` 運行中/healthy，health 為 `status=ok, integrationEnabled=false`，KM_CSIT_ENABLED=false。worker container `ce7f0d85564a6fa3ff960ed210df1fb53c250388808c9f16468e9075feef8230` 使用新 image，狀態 created/OFF，KM_CSIT_ENABLED=false。running API container 直接執行 production offline verifier PASS，10 個 deployed source/schema 檔案 hash 與 branch source 相同。原 DEV Compose 僅替換兩個 image tag，受保護 override、原 Compose 備份、前後 runtime/DB/health/CI evidence、rollback 指引存放 `/home/da40_ai_gb10/.km-control/csit-canonical-20261014/`，未記錄 secret。
7. 沒有發出新 ingestion/document pull/callback、沒有新 job、沒有重送或 resume 既有 Completed job、沒有執行 Live E2E。Human OIDC 真實登入、CSIT live callback 與 graph/numeric 業務場景仍待後續受控驗收；本次不能宣稱 Integration v1 完成或 Production acceptance。

**最終狀態：READY FOR CLEAN LIVE E2E。** 這代表 KM DEV code/schema/migration/image/disabled runtime/CI 已準備好做下一次受控的新事件驗收；integration 繼續 disabled，worker OFF。公開詳細證據：`docs/handoff/CSIT_CANONICAL_ADOPTION_20261014.md`。正式 source commit `bbc6039a...` 與實際 image revision 一致；之後的文檔記憶 commit 不改變 deployed code identity。

### 2026-10-14 callback builder canonical guard follow-up — source verified, deployment pending
Final audit found the production callback builder could serialize a Failed payload with blank error.code or error.message if handed an invalid internal IntegrationError. The builder now validates every built callback with its exact vendored canonical JSON Schema before Repository._outbox writes it. Four new tests prove blank/whitespace Failed fields are rejected at the production builder. Full isolated suite and packaged verifier reran: 265 passed, offline PASS. Existing deployed DEV images remain revision bbc6039 pending this follow-up code commit, CI and controlled image replacement. No Live E2E or new job/callback was executed.

### 2026-10-14 follow-up final: production callback builder schema gate deployed
The four new negative tests exposed malformed internal Failed error fields before outbox insertion. Production `build_callback_payload` now validates every callback payload with the exact vendored canonical schema and FormatChecker, including nonblank Failed error fields. Code commit `45108b1fb4a4672945d99238080f75069929f2ec` was pushed; full isolated suite 265 passed and packaged offline verifier PASS; GitHub CI run 38527129749 success. New API image sha256:64c88c2b463a798034a6e18ff45d9665cfcd48cdc7da65ec270d480f9aa6df33 and worker image sha256:d9613774ed05764314f2cce85f370fe1b3e34f4c30688d892ed15d2bddcb2c58f passed network-none offline verification and are deployed to KM DEV. API container 137abd9c24cbb5635084a8d4bcc05e0e285099ca4c4eea67645d8933291fccf71 is running/healthy, health status=ok/integrationEnabled=false; worker container 6f02a948ec07505c4daeb90048544b74d3195711839712b8feb62c88be4217a91 is created/OFF. Both have KM_CSIT_ENABLED=false and the code revision label 45108b1. The actual running API offline verifier PASS and ten source/schema SHA-256 values match checkout. `km_control.public` still has 1 Completed job, callbacks 1 Delivered/3 historical Failed, and all six lineage columns nullable. No new Live E2E, job, callback, or completed-job replay. Protected evidence and rollback paths are at `/home/da40_ai_gb10/.km-control/csit-canonical-20261014/`. Final status: READY FOR CLEAN LIVE E2E, with integration disabled and worker OFF; no Production acceptance claim.

## 2026-10-26：WiFi 專區深色介面優化分支

依使用者確認的深色網格、薄荷綠／青色方向，建立 `codex/wifi8-ui-polish-20261026`，以 `codex/wifi8-ui-20261026` 為基礎，調整 WiFi 專區共用樣式、窄螢幕導覽與 AI 面板繁中標籤。只修改 `frontend/wifi8/` 的 index、JS、CSS；`frontend/chat-v2.html` 與後端未變更。串流、回饋、新對話、分頁 sessionStorage 還原、LaTeX 轉純文字、引用與圖片縮圖程式及 `/api/wifi8/*` 路由均保留。新資產名稱為 `wifi8.267a4eaaedb8.js`、`wifi8.cf74a2f34cff.css`，雜湊按 Git blob bytes 計算，`index.html` 已更新。

驗證：`node --check` 通過；新檔名 SHA-256 前 12 碼與 Git blob 相符；API 路由字串和基線一致；既有功能標記齊全；`git diff --check` 通過。GitHub 分支已建立並推送，程式碼提交 `c49eaa543fbea8556c6679e9c79ca48988793cf1`。未部署至 TEST／DA40；後續由使用者部署並進行瀏覽器實測。
### 2026-10-26 後續：移除研發中樞左側技術知識專區

使用者要求移除截圖紅框中的左側導覽項目。已在 `frontend/chat-v2.html` 移除 `data-knowledge-zone="technical"` 導覽連結一行，其餘 CSIT、WiFi、4G/5G 子專區與設備預約入口未動。檢視差異確認只有該導覽連結被移除；`git diff --check` 通過。待提交並推送至 `codex/wifi8-ui-polish-20261026`，不觸及 TEST／DA40 部署。
### 2026-10-26 後續：新增 Confluence／Jira／TestRail 查詢專區

使用者要求在 chat-v2 左側 Knowledge zones 主功能列表加入「Confluence / Jira / TestRail 查詢專區」。已新增可點選入口、專區查詢上下文與 TestRail 範例提問；選取機制沿用既有 `data-knowledge-zone` 事件處理，既有聊天請求會包含該專區的名稱與 context。未改後端或新增外部連線，實際可查資料仍取決於既有 KM 助理與知識庫來源。靜態程式檢查確認入口、設定與上下文流程接通，`git diff --check` 通過。待推送至既有 `codex/wifi8-ui-polish-20261026` 分支；尚未部署。
### 2026-10-26 後續：頁首標題同步目前知識專區

使用者指出頁首仍顯示「研發知識中樞」，希望隨左側 Knowledge zones 選擇同步。已為 h1 加入 `knowledgePageTitle`，並在既有 `selectKnowledgeZone` 中以所選 zone 的 label 更新 textContent；DOMContentLoaded 的初始 CSIT 選取也會設定為「CSIT雜項專區」。因此其他使用既有知識區切換流程的專區同樣會顯示各自名稱，WiFi 入口仍依既有流程導向 WiFi SPA。靜態檢查確認所有 zone label 與頁首更新接點存在，`git diff --check` 通過。待推送至 `codex/wifi8-ui-polish-20261026`；未部署。
## 2026-11-17：CSIT 設備 AI 綜合分析完整實作（CSIT requirement doc）

Patty 轉交的 CSIT 需求文件要求一次完成單檔技術擷取、LLM 錯誤處理、設備跨文件綜合分析、可靠工作流程與 callback、測試與驗收，並在有核准部署程序時直接部署到 KM DEV。CSIT 指定的工作分支 `feature/csit-spec-v14-20261105` 實際上是 11/5 的舊 zone 分類需求、已併入 main，與本次無關；改用新分支 `feature/equipment-aggregate-analysis-20261117`，從 CSIT-System 在 Patty 指定的 baseline commit `d4d11f05486efe2be2ca74f8ab4f3808060500a1` 直接取得 `EquipmentAggregateAnalysisContracts.cs`、`EquipmentAggregateAnalysisService.cs`、`KmAnalysisCallbackController.cs`、`KmAnalysisContracts.cs`（含 `KmAnalysisMetadataValidator`）、`EquipmentKmMetadataProjection.cs` 等真實契約逐欄核對，不是自行設計的格式。

LLM 說明與結論：

1. 單檔技術擷取（doclib_metadata.py / v2_pipeline.py / v2_worker.py）：`technical` 的 11 個字串陣列欄位與 `measurements`、以及 EquipmentAttachment 的 `sourceSpecific.specifications/capabilitySummary/limitations` 改為實際從文件內容擷取，每一項技術事實都要求在原文中逐字出現才保留（不得猜測）。過程中發現兩個會被 CSIT 拒收的格式問題並修正：`measurements[].value` 依 CSIT 的 `KmAnalysisMetadataValidator.ValidTechnical` 必須是字串而非數字；`sourceSpecific.specifications` 依 CSIT 的 `EquipmentKmMetadataProjection` 必須是 `{field,value}` 物件而非句子字串（句子字串會被其 `Specification()` 直接丟棄）。
2. LLM 錯誤處理（doclib_llm.py / doclib_metadata.py）：新增 HTTP 429/5xx/timeout/連線錯誤的重試與退避（含 Retry-After），區分可重試與不可重試錯誤；重試用盡後拋出 `IntegrationError`，交給既有 job 層重試機制（`fail_job`/`retry_delays`），不再被 `except Exception` 整個吞掉後靜默回報空陣列成功。回覆無法解析成 JSON 時加一次修正提示重試，仍失敗則用明確標記讓 warnings 說出真正原因。
3. 設備跨文件綜合分析（equipment_aggregate.py / equipment_aggregate_models.py）：新增 `POST /api/integrations/csit/v1/equipment-aggregate-analyses`（預設關閉，`KM_CSIT_EQUIPMENT_AGGREGATE_ENABLED=true` 才啟用），依 CSIT manifest 的 FileId/Version/Sha256/KmJobId 核對 KM 自己已完成的單檔分析結果，識別不符就排除、從不假裝匹配；文件描述一致就合併並帶上所有來源 evidence，不一致就列入 conflicts 從不自行挑值；AnalysisResultId 原樣回報 CSIT 給的值，EvidenceId 由 KM 自行產生；沒有任何文件有技術內容時結果為空，不會裝成分析成功。
4. 可靠工作流程與 callback（equipment_aggregate_repository.py，新表 `km_csit_equipment_aggregate_requests`）：沿用既有 lease/attempt_count/next_retry_at 去重與重試模式，callback 透過既有 `km_csit_v13_callbacks` outbox 發送（Idempotency-Key=callbackId），沒有另建機制。`doclib_client.py` 新增 CSIT 409 回覆的五種分類（feature_disabled/callback_id_conflict/stale_or_mismatched_manifest/request_already_failed/stale_manifest），全部判定不可重試。
5. 測試：`tests/csit_v1/` 在隔離容器（無網路、用完即丟的測試 Postgres）跑了 **614 passed**，另 5 個既有失敗（neo4j/timescale 需要真實服務、test_zone_regression 缺少模組）已確認在 main 上同樣存在，與本次改動無關。涵蓋三份文件整合、跨文件矛盾、無技術內容文件、SHA256/KmJobId 不符排除、429/5xx/timeout/無效JSON 重試與退避、409 五種分類、worker lease 過期後被接手重啟恢復、lease 被搶走後 LeaseLost、重試耗盡轉 Failed、M2M 未授權(401)與 scope 不符(403)。**未做**：需要 CSIT 實際部署其契約才能跑的真實 CSIT×KM E2E（不屬於 KM 單方可完成的範圍，依規範不得用 Mock PASS 宣稱已完成）。
6. KM DEV 部署：對真實 `km_control` 資料庫 `public` schema 執行受控 migration（新表/序號/索引，callback outbox 的 kind check 增加 `equipment_aggregate`），確認既有 22 筆 v2 jobs、220 筆 callbacks 不受影響；`csit-mode.sh status` 確認部署前 `real` 模式 in-flight=0 才動手。用既有 Dockerfile（`~/knowledge-base/deploy/csit-integration-v1/Dockerfile`、`Dockerfile.worker`）以 commit `556643b` 建置新影像 `km-csit-integration:556643b-equipment-aggregate-20261117`、`km-csit-worker:556643b-equipment-aggregate-20261117`，更新 `~/.km-control/csit-mode/images.env`（舊值備份於 `images.env.before-556643b-equipment-aggregate-20261117`，容器 inspect 備份於 `~/.km-control/equipment-aggregate-deploy-20261117/`），用既有 `csit-mode.sh reapply` 換上新影像。部署後 health 正常、既有 `/api/integrations/csit/v1/ingestion-jobs`、`/api/integrations/csit/v2/document-jobs` 行為與之前完全一致（401 無效 token），新入口已存在且走同一套認證（401），in-flight 仍是 0，worker/api 日誌無新錯誤。新功能因預設關閉，對現有真實 CSIT 對接流量零行為改變。

Source commit：`556643b6f04083b3fd2cd1eded295fa26a0cc429`，分支 `feature/equipment-aggregate-analysis-20261117`（已推送 origin，**尚未**併入 main）。

**最終狀態：KM DEV 的 `km-csit-integration-api`/`km-csit-v1-dev-worker-1` 已換上含設備跨文件綜合分析功能的新影像並驗證無回歸，功能本身預設關閉待雙方驗收。尚未併入 main、尚未與真實 CSIT 做過這個新功能的真實端對端測試。**

## 2026-11-17：RCA 指標好壞方向（km_test.metric_dictionary.higher_is_better）
- 正式 DA40 的 km_test.metric_dictionary 原本 24 筆 higher_is_better 全為 NULL（比較只能標示 changed）。已填入 23 筆，total_count 刻意維持 NULL（只是筆數）。
- True：throughput、throughput_before_ho、throughput_after_ho、throughput_variation、rsrp、rsrq、rssi、sinr、ho_success、ho_success_rate、pass_count、pass_rate。
- False：fail_count、handover_duration、latency_rtt、latency_rtt_before_ho、latency_rtt_after_ho、latency_variation、max_latency_variation、max_ping_loss_count、max_throughput_variation、ping_loss_count、udp_lost_ratio。
- 這是工程慣例預設值，尚未經 CSIT 領域人員確認（尤其 latency_variation／throughput_variation 這類換手前後差值）。值只存在資料庫，重建資料庫需重新套用。
- 驗證：用唯讀 RCA 連線比較 2 份 wifi_throughput 報告，directions_defined=23，diffs 出現 improvement／regression（regression 85 筆）。CSIT 連動不受影響（in flight=0，api／worker healthy）。
- 還原：UPDATE km_test.metric_dictionary SET higher_is_better = NULL;
- 後續：src/report_numeric/query.py:150 仍寫死「higher_is_better 尚未定義」提示，尚未調整。

## 2026-11-17：RCA 歷史雜訊門檻（分支 rca-noise-threshold，commit ef63784 + 95e19d0，尚未併入 main）
- 比較與重點範圍的「顯著差異」門檻，改為「固定門檻」與「同產品、同報告類型歷史報告自然波動的 3 倍（中位數／MAD）」中較大者；歷史只會讓判斷更保守。少於 5 份歷史報告時沿用固定門檻，並在 pack.noise 與 findings.noise 說明。新增 src/report_numeric/noise.py，改 compare.py／findings.py／rca.py（提示新增 noise 說明）／rca_service.py／rca_routes.py（共用 compare.build_pack）。
- 部署：疊加映像 km-da40-web:rca-noise-95e19d0（底 km-da40-web:llm-usage-0e9a163）、km-test-web:rca-noise-95e19d0（底 km-test-web:llm-backup-86afb14），override 檔 ~/.km-control/compose/km-da40.rca-noise.image.override.yml，只重建 web 與 celery_search_worker。
- 驗證：新測試 11 筆通過；正式報告實測結果與部署前完全相同（132 筆顯著差異）。目前每個產品只有 1 份報告，所以此功能暫不會生效，等同一產品累積到 6 份以上才啟動。
- 還原：以 llm-profiles（web）與 llm-backup（worker）override 為最後一個檔重新 up 即回到 llm-usage-0e9a163／llm-backup-86afb14。
- 已知既有問題：tests/zone_pages/test_zone_pages.py::test_the_page_endpoints_answer_in_the_wifi_pages_shapes 在 main 上本來就失敗，與本次無關。

## 2026-11-18：CSIT v2 equipmentId 改為文字編號（修正設備附件刪除 HTTP 400，分支 agent/csit-v2-equipment-id-string-20261118，commit 4aa54cc，已推送 origin，尚未併入 main）
- 原因：`v2_models.py` 的 `V2Source.equipmentId` 與 `V2Resource.equipmentId` 是 `Optional[UUID]`，但 CSIT 送的是既有設備編號（`ApparatusFile.ApparatusId`，例如 A202611010810254176647，22 字元，不是 UUID）。重現結果：`resource.equipmentId`、`uuid_parsing`，API 回 400 `INVALID_CSIT_CONTRACT`。API 日誌與 kb-nginx 日誌在保留期間內沒有該筆真實請求，所以欄位是用同一份 payload 在部署前的程式碼重現確認，不是讀日誌。
- 修正：`equipmentId` 改為文字（1 到 128 字元、不得含控制字元），原樣保存在 request_payload、resource、清理執行檢視與 callback 回聲，不轉成 UUID；UUID 形狀的值仍可用（當文字）。其他欄位與文件類型不變。DB 的 `km_csit_deletion_jobs.source_type` 約束（DEV 實測）已包含 VendorFile／EquipmentAttachment，無需 migration。
- 測試：拋棄式 Postgres 上跑 tests/csit_v1、tests/csit_simulator、tests/test_csit_equipment_synthesis.py，713 通過；新增 3 組測試（含編號 A202611010810254176647 經 document-jobs 與 document-deletions 回 202 且儲存值不變）。另外 6 筆失敗（test_timescale_real_retry_no_duplicates、test_invalid_required_timestamp_rejected、CORRUPT_FILE 一筆、test_existing_zone_grant_selection 三筆）在未修改的 main 上同樣失敗，與本次無關。
- 部署（KM DEV）：部署前 in flight=0。用既有 Dockerfile（~/knowledge-base/deploy/csit-integration-v1）以 4aa54cc 建 `km-csit-integration:4aa54cc-equipment-id-20261118`（sha256:d3a95ad2cbffbdf2b4783b9925bf11bcd10d089a94bdcd4ab67a0e954bd8cfff）、`km-csit-worker:4aa54cc-equipment-id-20261118`（sha256:ff592373d0627d753a1ffa32b1ab973077334cb98a7dc1f2d55157bdd81ab201）。images.env 舊值備份 `~/.km-control/csit-mode/images.env.before-4aa54cc-equipment-id-20261118`，容器 inspect 備份 `~/.km-control/equipment-id-deploy-20261118/`，用 `csit-mode.sh reapply` 換上。注意：映像由 main 後續 commit 建成，所以 worker 影像也帶入 RCA 雜訊門檻的 report_numeric 檔案（只影響 RCA 讀取端，不在 CSIT 入庫路徑）。
- 驗證：API／Worker healthy、in flight 0；兩個容器內以 A202611010810254176647 驗證 v2 刪除請求皆通過；經 kb-nginx 所有 csit 路由無 token 皆回 401；`KM_CSIT_EQUIPMENT_AGGREGATE_ENABLED` 仍為 false。沒有重送 CSIT 那筆真實刪除工作。
- 還原：`cp ~/.km-control/csit-mode/images.env.before-4aa54cc-equipment-id-20261118 ~/.km-control/csit-mode/images.env && ~/.km-control/csit-mode/csit-mode.sh reapply`（回到 556643b-equipment-aggregate-20261117）。

## 2026-11-19 CSIT 回呼 409 日誌補強（KM-DEL-000061 調查後）
- KM-DEL-000061：KM 端 Completed/Completed、七項清理已驗證；兩筆 deletion2 callback（序號 221 Processing、222 Completed）收到 CSIT 409，依既定設計不重試，狀態 Failed（CSIT_CALLBACK_CONFLICT）。409 原因當時未被記錄，無法判定。
- 修改（commit 9d5805d，分支 agent/csit-callback-409-detail-20261119）：doclib_client.py 新增 conflict_detail()，409 時把回應 body 的 error/code/title/detail/message（各 120 字、僅可列印字元）放進 IntegrationError.message；doclib_worker.py 在失敗的 WARNING 日誌加上 detail。錯誤碼、重試規則、資料表不變。測試 tests/csit_v1/test_v2_spec141.py 新增 1 項，55 項通過；csit_v1 全套 629 通過，7 項為既有失敗（與修改前相同）。
- 部署（KM DEV）：in flight=0；用 ~/knowledge-base/deploy/csit-integration-v1 的 Dockerfile 與 Dockerfile.worker 以 src 為 context 建 km-csit-integration / km-csit-worker:9d5805d-callback-409-detail-20261119；舊 images.env 備份為 images.env.before-9d5805d-callback-409-detail-20261119，csit-mode.sh reapply。
- 未做：沒有重送、沒有改動 221/222；受控恢復需 CSIT 回報 409 原因後再決定。

## 2026-11-23 設備綜合分析:多值欄位不再當作衝突(設備 6666 調查後)
- 原因:`equipment_aggregate.py` 舊規則是「同一欄位出現兩個以上不同的值就是衝突」。設備 6666(兩份 Anritsu MT8821C 文件)因此得到 7 項衝突(MIMO、frequency、Supported 3GPP/3GPP2 Standards、產品名稱、型號、技術、標準),其實都不是互相矛盾:型號/技術/標準是清單,frequency 是基本範圍加選配,MIMO 是 4x4 與 8x8 的不同情境,且 frequency、MIMO 的兩個值來自同一份文件。
- 修改(分支 feature/equipment-aggregate-conflicts-20261123,工作目錄 ~/km-agg-fix,未 commit):依 Patty(CSIT)2026-11-23 的建議分三類。(1) 產品名稱/型號/技術/標準/軟硬體版本是清單,合併成一個值列出;(2) 同一份文件對同一欄位給多個值,或值後面寫了 (Option) 之類條件,不算衝突,條件拆成「欄位（條件）」;(3) 只有兩份不同文件對同一欄位、同一條件給出完全沒有交集的值才列為衝突。廠牌不同仍是衝突。多個型號時 warnings 改寫為「已全部列出,未判斷哪一個才是這台設備」。回傳格式(十個鍵與各欄位名稱)不變。
- 測試:新增 tests/csit_v1/test_equipment_aggregate_conflicts.py,7 項通過(含 6666 案例、不同文件互斥值仍為衝突、廠牌衝突仍在)。用 KM 資料庫實際儲存的 6666 兩份文件資料(唯讀)重算:舊規則 7 項衝突,新規則 0 項衝突,規格項目 15 變 22(這是當時那批舊入庫資料的數字;該批已刪除重新入庫,對目前資料應為 16 變 21,見 2026-11-25 一節)。沒有重跑需要 Postgres 的既有 test_equipment_aggregate.py。
- 部署(KM DEV):in flight=0;只重建 worker(分析在 worker 執行):`docker build -f ~/knowledge-base/deploy/csit-integration-v1/Dockerfile.worker -t km-csit-worker:agg-conflicts-20261123 ~/km-agg-fix`(sha256:c2cb6b45664e...,含 Tesseract OCR),API 映像不變(km-csit-integration:9d5805d-callback-409-detail-20261119)。舊 images.env 備份 `images.env.before-aggregate-conflicts-20261123`,容器 inspect 與修改內容備份在 `~/.km-control/aggregate-conflicts-deploy-20261123/`(含 patch,sha256 d9ed1f31...),用 `csit-mode.sh reapply` 換上。
- 驗證:worker 與 API healthy,in flight 0,KM_CSIT_EQUIPMENT_AGGREGATE_ENABLED 仍為 true,新映像內 Tesseract 在、新規則存在。沒有主動送出任何 CSIT 分析請求;CSIT 端要在重新觸發 6666 的分析後才會看到新結果,也還沒確認 CSIT 對合併後較長字串(技術欄約 500 字)的接受情形。
- 還原:`cp ~/.km-control/csit-mode/images.env.before-aggregate-conflicts-20261123 ~/.km-control/csit-mode/images.env && ~/.km-control/csit-mode/csit-mode.sh reapply`(回到 km-csit-worker:9d5805d-ocr-20261120)。

## 2026-11-23 設備儀器專區問不到 MT8821C 頻率:嵌入向量去掉頁面快照/圖片連結行
- 現象:KM DEV da40 實例的設備儀器專區問「MT8821C 支援哪些頻率範圍?」回「找不到相關內容」,但型錄封面寫著 30 MHz to 3.8 GHz / 3.8 GHz to 6.0 GHz (Option)。原因:PDF 轉文字每頁加「頁面快照引用/內嵌圖片/圖片 n」的 asset:// 行,這些行被一起切段、一起算向量,封面段落的向量被稀釋,搜尋排名第 22,而專區問答只把前 8 段給模型。
- 另一個容易混淆的原因:nginx 依 cookie `km_instance_route` 分流,default/test → kb-web(test 實例,資料庫 km_csit_docs_test,只有壓力測試假文件),da40 → km-da40-web-1(km_csit_docs,CSIT 真實文件)。連到 test 實例問 MT8821C 一定找不到。
- 修改(分支 feature/equipment-aggregate-conflicts-20261123,工作目錄 ~/km-agg-fix,未 commit):新增 src/csit_integration_v1/embedding_text.py(去掉參考行,整段只剩參考時退回原文);doclib_pipeline.py 與 v2_pipeline.py 的 Qdrant writer 只對「算向量的文字」套用,存下來的 content、段落編號、id、引用都不變。v1 writer(Test Report)不動。新增 tests/csit_v1/test_embedding_text.py,6 項通過。
- 現有資料:tools/reembed_zone_documents.py(預設 dry run;--apply 先備份舊向量再更新;--restore 還原)。km_csit_docs 150 段中 26 段(2 份 PDF:MT8821C_Product Brochure.pdf 19 段、Askey_SIT_ MT8821C 修改檔 V1.pdf 7 段)重算向量,新舊向量餘弦相似度 min 0.526 / mean 0.896 / max 0.992;集合仍為 150 段,沒有重新下載文件,沒有連 CSIT。備份:~/.km-control/embed-clean-deploy-20261123/km_csit_docs-vectors-before-20261123-054824.json。
- 部署(KM DEV):in flight=0;只重建 worker 映像 km-csit-worker:embed-clean-20261123(含前一個衝突判斷修改與 Tesseract OCR),API 不變。舊 images.env 備份 images.env.before-embed-clean-20261123;容器 inspect、diff(sha256 a1bc10c1aa73...)備份在 ~/.km-control/embed-clean-deploy-20261123/。
- 驗證(da40 實例,專區問答程式實測):「MT8821C 支援哪些頻率範圍?」「基本機和選配的頻率範圍分別是多少?」「MT8821C Radio Communication Analyzer 的頻率範圍是多少?」皆答對並附引用;MT8821C 與 MT8820C 差別、Combiner、選配 RF 硬體也答得出來。IxVeriWave、Telefonica Veriwave 回找不到是因為這些文件不在 da40 的真實資料裡(只在測試堆疊)。只驗證了這組問題,不是完整的檢索品質評測。
- 還原:`cp ~/.km-control/csit-mode/images.env.before-embed-clean-20261123 ~/.km-control/csit-mode/images.env && ~/.km-control/csit-mode/csit-mode.sh reapply`;向量還原:用舊 worker 映像或同一映像執行 `python /tools/reembed_zone_documents.py --backup-dir DIR --restore <備份檔>`。
- 未做:先清掉參考行再切段(會改變段落編號,要重新匯入);zone 問答仍會把參考行當成段落內容給模型與使用者看。

## 2026-11-24 PR #64 各 commit 與 KM DEV 執行中映像的對照(逐檔 md5 比對)
- 方法:用暫時容器讀映像內 `src/`、`migrations/` 檔案的 md5,與 #64(24572a5..b39d329)每個 commit 當時的檔案版本比對;沒有動執行中的容器。程式路徑:worker 映像在 /app,API 映像在 /integration。
- 對照(PR #64 已於 2026-11-24 合併進 main,合併本身不改變執行中的系統,CI 只跑測試、沒有部署步驟):

| commit | 內容 | CSIT worker `km-csit-worker:embed-clean-20261123` | CSIT API `km-csit-integration:9d5805d-callback-409-detail-20261119` |
|---|---|---|---|
| 4aa54cc | v2 equipmentId 接受 CSIT 文字編號 | 已上線 | 已上線 |
| 9d5805d | 409 回應原因寫進日誌 | 已上線 | 已上線 |
| cf06d87 | worker 還原 Tesseract OCR 疊層與自我測試 | 映像內有 tesseract,應已上線(只確認執行檔,沒比對疊層內容) | 沒有這一層 |
| 30476da | 設備彙總:多值事實不算衝突 | 已上線 | 未上線(仍是舊版) |
| 4a6c330 | embedding 去掉頁面快照/圖片參考行 | 已上線 | 未上線(仍是舊版) |
| 8f92994 | PDF OCR(KM_CSIT_PDF_OCR=1 才啟用,預設關) | 未上線(pdf_ocr.py 不在映像內) | 未上線 |
| b39d329 | CI 測試映像補 pypdf==5.9.0(requirements.txt 與 lock) | 未上線(只改相依檔;worker 映像本來就有 pypdf) | 未上線;下次重建 API 映像會多裝 pypdf,加密 PDF 會被辨識為 ENCRYPTED_DOCUMENT |
| 0008911、99f3675、10c6e09 | 只有 PROJECT_MEMORY 紀錄 | 無程式 | 無程式 |

- 限制:只比對 CSIT 的兩個映像;km-da40-web 等其他映像未比對(#64 改到的檔案都在 csit_integration_v1/ 底下,預期不影響)。Dockerfile.worker-ocr 這類部署檔不在映像檔案裡,無法逐檔驗證。
- 同日發現(尚未修,需先討論):RCA 的驗收器(src/report_numeric/rca.py 的 `allowed_numbers`/驗收)會把韌體版本 `V0.0.7` 拆出 `0.7` 誤判為「證據包以外的數字」,基準測試 12 個案例中 10 個第一次回答被打回、多一輪修正。建議方案 B:證據裡出現過的三段以上點分版本字串,連同相鄰片段一併登記為允許數字(只擴大允許集合)。RCA 評估案例與結果在主機 ~/km-rca-eval/(合成案例,未進 git)。
- 原則(2026-11-24 使用者指示):RCA 的任何設計與修改,都不能碰到或影響真實 KM 與 CSIT 的現有功能與程式碼;若會影響,必須先討論。

## 2026-11-24 RCA 驗收器修正(PR #67)部署到 KM DEV
- 修改:`src/report_numeric/rca.py` 加 `_dotted_pairs`(+14 行),證據包或使用者問題裡出現的三段以上點分版本字串,相鄰片段登記為允許數字;只擴大允許集合,模型自己編造的版本仍會被抓到。新增 `tests/csit_v1/test_rca_verify_versions.py`(6 項)。PR #67 已合併進 main(合併提交 d002d3a),CI 腳本 695 通過、5 略過、0 失敗。
- 映像:以 `km-da40-web:rca-noise-95e19d0` / `km-test-web:rca-noise-95e19d0` 為底,只多一層 `COPY rca.py`,新標籤 `rca-verify-d002d3a`(兩個映像各一)。檔案內容取自修正提交 1435632,md5 `7aaa5e17…`;映像標籤用合併提交 d002d3a 命名,未另外核對合併提交裡此檔的內容。
- 部署(KM DEV,使用者授權):換前 CSIT 進行中任務 real/live=0、sim=0,搜尋 worker 兩個節點皆無執行中任務。只重建 `km-da40-web-1` 與 `km-da40-celery_search_worker-1`(`docker compose -p km-da40 --env-file ~/.km-control/planes/da40.env` 加原設定檔鏈,最後加 `~/.km-control/compose/km-da40.rca-verify.image.override.yml`,`up -d --no-deps`)。換後兩容器內 rca.py md5 皆為 7aaa5e17…,Celery 回應 pong,CSIT API、worker 仍 healthy 且映像未變。正式 KM(kb-*)與所有 CSIT 容器未動。
- 還原:設定檔鏈最後改成 `km-da40.rca-noise.image.override.yml`(舊檔未動),再對這兩個服務執行 `up -d --no-deps`。
- 限制:尚未用真實 RCA 請求做端到端測試;基準重跑只有 3 個案例加 c01 兩次,只代表方向。單位誤寫(dB 寫成 %)與數量詞(「其中一個」對 3)兩類驗收缺口尚未處理。

## 2026-11-24 RCA 頁面文字改為「測試報告差異分析」(靜態檔,不在 git)
- 原因:現行 RCA 實際是「差異比對加待驗證假設」,不是真正的根因分析,為避免讓使用者期待過高,使用者要求把名稱改為「測試報告差異分析」。
- 位置:`/srv/knowledge-base-production-rebaseline-20260829-v3/.frontend-build-runtime-user8/zones/csit/`(只被 kb-nginx 唯讀掛載;改主機檔案即生效,沒有重啟容器)。這兩個檔案不在 git,沒有 PR。
- `rca.html`:分頁標題、左側選單項目、頁面副標題、狀態列(`RCA 報告分析`/`RCA 分析` → `測試報告差異分析`);頁尾 `RCA 結果為待驗證的假設…` → `差異分析結果為待驗證的假設…`;區塊標題 `③ 可能的原因分析` → `③ 差異的可能原因`(新名稱由我擬定);後端未啟用的錯誤訊息 `RCA 後端尚未啟用…` → `差異分析後端尚未啟用…`。程式用的字串 `RCA is not enabled`、變數名 RCA_TITLE/RCA_NOTE、API 路徑 /api/rca/v1 沒動。
- `rca-nav.78869cc29c6f.js`:專區其他頁面的左側選單 `RCA 分析` → `測試報告差異分析`。檔名帶雜湊碼沒改,瀏覽器可能快取舊文字,需強制重新整理。
- 備份(同目錄):`rca.html.before-title-20261124`(改標題前)、`rca.html.before-footer-20261124`(改頁尾與區塊標題前)、`rca.html.before-errmsg-20261124`(改錯誤訊息前)、`rca-nav.78869cc29c6f.js.before-title-20261124`。還原:把需要的備份複製回原檔名;要完全還原則複製 `before-title` 的兩份。
- 限制:錯誤訊息平常看不到,只確認檔案內容,沒有在畫面實際觸發。API 路徑、後端模組與程式名稱仍叫 rca,沒有改。

## 2026-11-24 報告差異分析頁面:加入摘要與「能不能直接比」檢查(靜態檔,不在 git)
- 位置與備份:同上資料夾的 `rca.html`;換版前備份為 `rca.html.before-readability-20261124`(換版前已確認線上檔與修改底稿 md5 相同)。新檔 32,809 位元組,md5 `c640091fde1015e11792e3981d45c4ba`。不需重啟,瀏覽器需 Ctrl+F5。
- 內容:純前端,用比較結果現成欄位產生,不呼叫模型、不改後端、不動 API。結果區新增「摘要」與「這幾份報告能直接比嗎?」兩區塊;排序改為摘要 → 能不能比 → Pass/Fail 變化 → 重點範圍(依變化幅度由大到小)→ 原有統計/變因/明細/門檻/資料缺口。
- 判斷規則為我擬定、未經領域人員確認:測試日期相差超過 30 天算「不同」;韌體不同只標「不同」不計為前提問題;範圍層級的百分比只寫正負,不標退步/進步。
- 方向資料:此次真實比較結果顯示 `directions_defined` 有 23 個指標(退步 85、進步 47),先前「全為空」的說法已過時;誰何時填、是否經領域人員確認,沒有紀錄可證實。
- 驗證:用 KM 主機兩份真實 Throughput 報告的比較結果,在本機頁面(網路請求以測試資料取代)渲染,各區塊正常、主控台無錯誤;換版後以發布埠 3030 讀取回應 200 且含新區塊文字。只測過這一組;RvR、三份以上、單一變因情形未渲染;線上頁面尚未實際用瀏覽器看過。
- 還原:把備份複製回 `rca.html`。
- 未做:RvR 曲線疊圖、圖表、篩選、離門檻距離等第二、三優先項目;此檔案仍不在 git。

## 2026-11-25 設備 6666 分析結果 21 筆 vs 先前預期 22 筆(唯讀根因確認,Patty 要求)
- 結論:21 筆是目前資料的正確結果,KM 程式沒有 Bug,不需修改。22 筆是舊入庫資料的重算數字,不是目前資料該有的。
- Worker:KM-EQAGG-000007(2026-11-23 17:15 台北)與 000008(2026-11-25 09:21)同一個 worker_id、同一個容器(km-csit-v1-dev-worker-1,2026-11-23 13:47 啟動後 RestartCount 0),映像 km-csit-worker:embed-clean-20261123(sha256:1a7223b1...)。舊 Job 執行時新的衝突判斷已生效。
- 輸入:兩個 Job 的請求只有 requestId、requestedAt 不同;documents、kmJobId(KM-ING-000031/32)、analysisResultId、SHA256 完全相同;Result JSON 完全相同。用同一請求與資料離線重算(目前映像與 ~/km-agg-fix 原始碼各一次)得 21 筆,與實際回傳逐項相同,所以不是快取。
- 21/22 差異原因:資料差異。2026-11-23 17:13 兩個附件被重新送入,舊 KM-ING-000029/30(舊文件 ID 00d178a7…、443e6e2c…)狀態 Deleted、結果已清空,新文件 ID 5ba51829…、6e43ed00… 產生了不同的單檔分析(檔案 SHA256 相同,抽出欄位不同,例如廠牌 ANRITSU 變 Anritsu)。舊批:舊規則 15 筆規格+7 項衝突,新規則 22;新批:舊規則(映像 556643b)16 筆+5 項衝突,新規則 21。舊批多出的兩項衝突是 frequency 與 Supported 3GPP/3GPP2 Standards,新批沒有。舊批資料已不存在,22 無法重現。
- 單檔分析由模型抽取,推測同一檔案重新入庫會讓抽出欄位略有不同(推測,單檔結果沒有記錄所用模型)。
- 驗收建議:不要以規格筆數為準;看 0 項衝突,以及基本頻率、選配頻率、MIMO、多型號警告是否正確。
- 沒有做:未改任何資料庫、程式或 CSIT,未重送文件、未重跑 E2E、未啟用 OCR。

## 2026-11-25 相同內容文件:KM 只偵測、不阻擋(PR #69)與權限模擬的相關實測
- 決定:CSIT 送來「不同紀錄、內容相同(SHA256 相同)」的文件時,KM 先偵測、不阻擋、不合併。規格 v1.4.1 3.1 明寫不得以檔名或 SHA256 合併不同來源紀錄(同一檔案可能合法附在兩張申請單),且 KM 不是文件的權威。
- KM 現況(讀 KM DEV 的 v2 收件程式,未實際送請求驗證):只以識別碼去重,不看內容。同 eventId 重送回原 kmJobId;同 (sourceType, sourceEntityId, version) 已有 Accepted/Processing/Completed 工作回 CANONICAL_JOB_EXISTS;Failed 或 Deleted 的會被當成新的接受;已刪除版本回 DOCUMENT_DELETED。SHA256 只用於下載後比對 CSIT 宣告值(CHECKSUM_MISMATCH),不用於找重複。
- 版本取代(規格 v1.4/v1.4.1 第 6.1 節):新版帶 supersedes(舊文件 ID、舊版本、舊 SHA256);KM 先完成新版索引,再把舊版標 Superseded、不可供現行檢索;新版失敗舊版不動;永久刪除另走第 7 節精確刪除。KM 實作:標記向量片段 index_state=Superseded 與工作紀錄,不刪除;專區預設搜尋排除,問題含歷史字眼時才一併找(此為 KM 自加行為,規格未要求)。KM 不比較版本號大小,只檢查 supersedes 不得指向自己;沒帶 supersedes 的同內容新文件 ID 會成為另一份現行文件。TestReport 新版本不支援(REPLACEMENT_NOT_SUPPORTED)。規格沒定義權限在取代時是否繼承。
- PR #69(已合併,main 8c29d8e):新增 `src/csit_integration_v1/duplicate_content.py` 與 `tests/csit_v1/test_duplicate_content.py`。唯讀報告:掃 v1 測試報告、v1 文件專區、v2 三張工作表,依 SHA256 分組;同一文件的重試、Failed、Deleted、Superseded 不算;SHA256 相同但大小不同會標出;連線在伺服器端設為唯讀。不改既有檔案、不碰收件流程、無資料庫遷移。用法(worker 容器內):`python -m src.csit_integration_v1.duplicate_content [--json]`。CI:704 通過、5 略過(原 695)。**未部署**:KM DEV 目前映像沒有此檔,要用需重建 worker 映像並重啟 worker。
- KM DEV 真實資料試跑(唯讀):6 組內容相同文件,其中 5 組 TestReport(4、3、2、2 份,檔名如 SIT-SR-SC-NR-Handover-SCU2050-EV-V004.xlsx)、1 組 3 份 VendorFile(同一張螢幕截圖);最後一組檔名不同、內容相同(live-drill-report.xlsx 與 zone-report.xlsx)。不知道是真實重複上傳還是測試演練。先前只掃 v2 與文件專區而說「只有 1 組」是錯的,當時漏掃 v1 測試報告表。內容相同的兩份測試報告,差異分析比較結果會全為 0。
- 權限模擬實測(隔離測試堆疊,未碰 KM DEV 與正式 KM):內容相同、文件 ID 不同的兩份文件,KM 各自入庫(各有 kmJobId、各自權限),改其中一份權限不影響另一份。缺口:(1) 一份限制、一份公開時,公開副本讓無權限者讀到內容(規格決定的結果,要由 CSIT 在來源端保證相同檔案權限一致);(2) 專區問答先檢查「最符合問題的段落」使用者能否讀,不能就整題拒絕,相同內容時排序偏向較晚入庫的副本,導致有權限讀另一份的人被誤拒(實驗碼缺口,尚未修)。測試集合留有 4 份 twin-* 測試文件;測試腳本在主機 /tmp,未入庫。
- 未做:收件時日誌警告(會動共用的 v2_repository.py)、回報 CSIT、資料庫欄位(需契約變更與遷移);報告顯示權限一致性(主線無權限概念,僅實驗分支 #65 有);向 CSIT 確認權限繼承、歷史查詢、保留期限。

## 2026-11-25 重複偵測工具(PR #69)部署到 KM DEV
- 部署前:in flight 真實/模擬皆 0。只換 worker,API 不變(仍 km-csit-integration:9d5805d-callback-409-detail-20261119,啟動時間 11/20)。
- 做法:疊加映像,以現行 km-csit-worker:embed-clean-20261123 為底,只 COPY 一個檔案 `src/csit_integration_v1/duplicate_content.py`(取自 main 8c29d8e,md5 f73f4f79…,與審過版本相同),標籤 km-csit-worker:dup-report-20261125(sha256:72a61981fea356c66d5df2449aede7f2a788665222e2e923a2863d44fc0535d0)。改 `~/.km-control/csit-mode/images.env` 的 KM_CSIT_WORKER_IMAGE 後執行 `csit-mode.sh reapply`。
- 驗證:worker healthy,容器使用新映像,容器內檔案 md5 正確;worker 環境變數換版前後逐項相同;工具在容器內可執行並報出 6 組內容相同文件(與試跑一致),只讀。沒有送文件測試收件,也沒有看換版後 worker 日誌內容。
- 使用:`ssh da40_ai_gb10@100.65.63.58 "docker exec -w /app km-csit-v1-dev-worker-1 python -m src.csit_integration_v1.duplicate_content"`,加 `--json` 輸出 JSON。
- 備份與還原:`~/.km-control/dup-report-deploy-20261125/`(含 worker-inspect-before.json、建置內容)與 `images.env.before-dup-report-20261125`。還原:`cp ~/.km-control/csit-mode/images.env.before-dup-report-20261125 ~/.km-control/csit-mode/images.env && ~/.km-control/csit-mode/csit-mode.sh reapply`(回到 embed-clean-20261123)。
- 範圍:只在 KM DEV,不碰正式 KM、CSIT;收件流程沒改,文件仍照常接受、不阻擋。

## 2026-11-25 BUG-003 修正(PR #71)與收件時重複警告(PR #72)部署到 KM DEV
- PR #71(已合併,main 5c1cd69):`src/graphrag/__init__.py` 的 `GraphRAGPipeline.extract_entities` 原本把關係的來源實體名稱 `rel["source"]` 覆寫成文件名,`build_graph` 因此找不到實體、關係寫不進圖譜。改為實體名稱留在 `source`,文件名放 `doc_source`,寫入邊時 `r.source = rel.doc_source`(與 `extract_entities.py` 慣例一致)。`GraphRAGPipeline` 全專案沒有呼叫端,屬潛在缺陷,線上行為不變。新增 `tests/test_graphrag_relationship_source.py`(2 項,修正前失敗、後通過);該檔不在 CI 腳本收集範圍,不會自動執行。**未部署**(無呼叫端,不需要)。
- PR #72(已合併,main 8549b10):v2 收件(`V2Repository.submit_job`)交易提交後,另開唯讀連線(`SET TRANSACTION READ ONLY`)查三張工作表中 SHA256 相同、文件身分不同的有效工作,記一筆 WARNING(記錄器 `km.csit.duplicate_content`,內容含新舊 kmJobId 與 SHA256 前 12 碼)。只偵測不阻擋:工作照常接受、回應不變、不回報 CSIT。檢查在提交之後並以 try/except 包住,出錯(含資料庫錯誤)不會讓收件失敗或回滾;同 eventId 重播不重複警告。新增 `tests/csit_v1/test_duplicate_intake_warning.py`(6 項)。CI:710 通過、5 略過(原 704)。只涵蓋 v2 路徑,v1 測試報告與文件庫舊路徑沒有警告。未做反向驗證(移除實作看測試是否失敗)。
- 部署前唯讀檢查:三表筆數 24/26/32,SHA256 欄位無索引(全表掃描),新查詢實測 0.14 毫秒;資料到數十萬筆以上才需要補索引。
- 部署(KM DEV):部署前 in flight 真實/模擬皆 0,模式 real。API 與 worker 都換:疊加映像,各自以現行映像為底(API 底 km-csit-integration:9d5805d-callback-409-detail-20261119,worker 底 km-csit-worker:dup-report-20261125),只 COPY `v2_repository.py` 與 `duplicate_content.py`(取自 main 8549b10)。先確認兩底映像的 v2_repository.py 等於 #72 之前的 main(md5 309014c0…)才疊加。新標籤 km-csit-integration:dup-intake-20261125(811538c90177)、km-csit-worker:dup-intake-20261125(a042b1ce35ba)。改 `images.env` 後 `csit-mode.sh reapply`。API 重啟有短暫空窗(CSIT 是否重試未確認)。
- 驗證:兩容器 healthy、API 重啟 0 次、日誌無 error;容器內 v2_repository.py md5 87b7f06f… 與 main 相同。**沒有送測試事件,警告尚未在 KM DEV 實際出現**;要等下一個內容相同的 CSIT 文件進來才會看到。
- 備份與還原:`~/.km-control/dup-intake-deploy-20261125/`(api/worker-inspect-before.json、建置內容)、`images.env.before-dup-intake-20261125`。還原:`cp ~/.km-control/csit-mode/images.env.before-dup-intake-20261125 ~/.km-control/csit-mode/images.env && ~/.km-control/csit-mode/csit-mode.sh reapply`(回到 API 9d5805d-callback-409-detail、worker dup-report-20261125)。
- 範圍:只在 KM DEV,不碰正式 KM、CSIT、Shared Identity;契約、回應、資料表結構都沒改。
- 對照上一段:「未做」清單中的「收件時日誌警告」現已完成(僅 v2 路徑);回報 CSIT 與資料庫欄位仍未做。

## 2026-12-29：獨立登入服務（尚未部署）

使用者決定：登入做法與 Shared Identity 相同，但要另做一套完全獨立的，不使用、不連線、不影響既有的 CSIT／Shared Identity 系統；提問對象先以公司同事為主。
- 新增 `km_identity/`（登入頁、帳號管理、逐人開通、臨時密碼、OIDC）與 `deploy/identity/`（自己的資料庫、金鑰與容器）；KM 端為 `src/independent_identity.py`，由 `KM_IDENTITY_MODE=independent` 開啟，未設定時維持原行為。
- 預設只准「CSIT 內部」進入，因為這版 KM 沒有逐份文件權限。
- 已驗證：自動測試 20 項，以及在 PostgreSQL 上以 Chrome 走完建帳號、換密碼、開通、登入、撤權、登出、停用。未驗證：容器映像建置、本機 3030 的 Nginx 與實際部署。
- 接上本機 3030 前要先盤點以固定金鑰呼叫 KM API 的程式，並取得使用者同意。設定見 `deploy/identity/README.md`。

## 2026-12-29：獨立登入已接到使用者電腦的 localhost:3030

使用者選擇直接接到 3030。只限該電腦使用，未改動 KM DEV、正式 KM、CSIT 或 Shared Identity，PR #74 尚未合併。
- 做法：以原有映像加入 PR 的檔案並另取標籤，設定放在電腦 WSL 的 `~/km-identity-deploy/`（啟動時需要，不可刪除）；備份在 `~/km-backups/pre-identity-20261229/`，兩處都含機密，不進 Git。
- 切換時發現並修正：`app/core/config.py` 的舊 OIDC 設定共用 `KM_OIDC_ENABLED` 且只接受 HTTPS，使 web 無法啟動，現在獨立登入模式會停用舊流程；Nginx 只在啟動時解析容器位址，web 重建後可能送錯資料區，需動態解析（見 `deploy/identity/README.md`）。
- 已在 3030 驗證：未登入全部擋下、換密碼、進入群島、WiFi 資料、登出、停用與撤銷立即失效、重跑啟動腳本。未驗證：真正重新開機、閒置超過 15 分鐘、AI 問答的實際回答、還原指令。
- 之後改 KM 後端程式，需要重建 web 與 control 映像才會在 3030 生效。
