# 獨立登入服務

登入流程比照 Shared Identity 的設計，但帳號、密碼、資料庫、簽章金鑰、網址與容器都是自己的。它不連線、不匯入也不修改 CSIT 或 Shared Identity。

## 行為

| 項目 | 行為 |
|---|---|
| 登入 | KM 導向獨立登入頁（OIDC Authorization Code＋PKCE S256），登入後帶回 KM |
| 帳號 | 只能由帳號管理者建立；臨時密碼只顯示一次、24 小時內有效，第一次登入必須更換 |
| KM 資格 | 逐人開通「一般使用者」或「KM 管理者」；帳號管理者不會自動成為 KM 管理者（第一位管理者例外，兩者都有） |
| 逐次確認 | KM 每次收到請求都向登入服務確認。停用、撤銷資格、改角色、調部門、重新核發密碼後，舊的登入立即失效；查不到時一律拒絕 |
| 防猜測 | 同一帳號 15 分鐘內失敗 5 次會暫時鎖定 |
| 身分類別 | 預設只有「CSIT 內部」能進入 KM。這版 KM 沒有逐份文件權限，開放「外部 RD」等於讓其他部門看到全部資料，因此要由部署設定 `KM_IDENTITY_ALLOWED_CATEGORIES` 明確開放 |

管理者不能變更自己的帳號，因此至少要有兩位帳號管理者。

## 啟動

1. 依 `identity.env.example` 建立環境檔，放在儲存庫以外。
2. `docker compose --env-file <環境檔> -f deploy/identity/docker-compose.yml up -d --build`
3. 建立第一位帳號管理者（臨時密碼只顯示一次）：
   `docker compose --env-file <環境檔> -f deploy/identity/docker-compose.yml exec identity python -m km_identity.bootstrap --account <帳號> --employee-no <工號> --name <姓名> --department CSIT --position <職稱> --email <Email>`
4. 開啟 `http://localhost:4680/admin/accounts` 登入並建立其他帳號。

備份要包含資料庫與 `identity_keys` 卷。簽章金鑰遺失時會自動產生新的，使用者重新登入即可。

## 接上 KM

未設定 `KM_IDENTITY_MODE` 時，KM 維持原本的登入方式。接上時，control-auth 與 KM web 都要設定下列變數，並重建容器：

| 變數 | 值 |
|---|---|
| `KM_IDENTITY_MODE` | `independent` |
| `KM_IDENTITY_INTERNAL_URL` | `http://km-identity:8000`（加用 `docker-compose.km-network.yml`） |
| `KM_IDENTITY_INSTANCE_IDS` | 登入後可進入的資料區，例如 `da40` |
| `KM_IDENTITY_DISPLAY_NAME` | 與登入服務相同的名稱 |
| `KM_OIDC_ENABLED`、`KM_OIDC_CLIENT_AUTH_METHOD` | `true`、`client_secret_basic` |
| `KM_OIDC_ISSUER` | 與 `KM_IDENTITY_ISSUER` 完全相同 |
| `KM_OIDC_AUTHORIZATION_ENDPOINT`、`KM_OIDC_END_SESSION_ENDPOINT` | `<issuer>/connect/authorize`、`<issuer>/connect/logout`（瀏覽器使用） |
| `KM_OIDC_TOKEN_ENDPOINT`、`KM_OIDC_JWKS_URI` | `http://km-identity:8000/connect/token`、`http://km-identity:8000/connect/jwks`（容器之間使用） |
| `KM_OIDC_CLIENT_ID`、`KM_OIDC_CLIENT_SECRET` | 與登入服務相同 |
| `KM_OIDC_REDIRECT_URI`、`KM_OIDC_POST_LOGOUT_REDIRECT_URI` | `<KM 網址>/oidc/callback`、`<KM 網址>/oidc/logout/callback` |
| `KM_OIDC_CLAIM_MAPPING_JSON` | `{"account":"account","name":"name","email":"email","department":"department"}` |
| `KM_<資料區>_PUBLIC_ORIGIN` | KM 網址；`http://` 只接受本機 |
| `KM_CONTROL_DB_URL`、`KM_CONTROL_SESSION_SIGNING_KEY`、`KM_ENTRY_SESSION_SIGNING_KEY` | control-auth 與 web 必須使用相同的值；不可與其他環境共用 |

接上後的差異：
- 原有本機帳號保留在資料庫，但不能再登入；註冊、本機密碼、帳號管理與手動綁定 API 回覆 410。能力授權 API 不變。
- 所有資料 API 與 `/ws` 都需要登入。以固定金鑰呼叫 KM API 的外部程式（例如報告上傳）也會被擋下，接上前要先盤點。
- 同一個入口背後的每個資料區都要設定 `KM_IDENTITY_MODE`，包括不開放登入的；漏掉的資料區仍可匿名讀取。
- Nginx 必須把靜態頁也交給 `/api/auth/me` 檢查，並讓 `/login.html`、`/oidc/`、`/signed-out`、`/_control/api/` 免登入。
- Nginx 轉送到 web 與 control-auth 時要動態解析容器位址（`resolver` 加上以變數指定的 `proxy_pass`）；只在啟動時解析，容器重建後可能送到錯的資料區。
- Nginx 沒有資料區 cookie 時，預設要轉到可登入的資料區；導向登入頁用 `$scheme://$http_host`，並把 `/hub/` 加入登入後的返回路徑。
- 開機或健康檢查腳本要改用免登入的 `/health`，並載入同一份設定，否則重開機後會回到舊的登入方式。

還原方式：移除 `KM_IDENTITY_MODE` 並重建兩個容器。
