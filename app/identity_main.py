"""獨立登入服務的啟動入口；不匯入 src，也不提供任何 KM 業務 API。"""
from km_identity.app import create_app

app = create_app()
