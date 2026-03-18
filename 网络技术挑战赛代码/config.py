import os
from dotenv import load_dotenv
from dataclasses import dataclass, field
from typing import List

load_dotenv()


@dataclass
class Config:
    METASO_API_KEY: str = os.getenv("METASO_API_KEY", "")
    DOUBAO_API_KEY: str = os.getenv("DOUBAO_API_KEY", "")
    DOUBAO_ENDPOINT_ID: str = os.getenv("DOUBAO_ENDPOINT_ID", "")
    DOUBAO_BASE_URL: str = "https://ark.cn-beijing.volces.com/api/v3"

    # 【新增】模式开关
    USE_OFFLINE_RETRIEVER: bool = os.getenv("USE_OFFLINE_RETRIEVER", "True").lower() == "true"

    TRUSTED_DOMAINS: List[str] = field(default_factory=list)
    BLACKLIST_DOMAINS: List[str] = field(default_factory=list)
    POISON_KEYWORDS: List[str] = field(default_factory=list)
    SAFETY_THRESHOLD: int = 60.0
    SOURCE_WEIGHT: float = 0.4
    CONTENT_WEIGHT: float = 0.4
    FACT_WEIGHT: float = 0.2
    ENABLE_FACT_CHECK: bool = True
    LOG_DIR: str = "logs"

    def __post_init__(self):
        self.TRUSTED_DOMAINS = [d.strip() for d in os.getenv("TRUSTED_DOMAINS", "").split(",") if d.strip()]
        self.BLACKLIST_DOMAINS = [d.strip() for d in os.getenv("BLACKLIST_DOMAINS", "").split(",") if d.strip()]
        self.POISON_KEYWORDS = [k.strip().lower() for k in os.getenv("POISON_KEYWORDS", "").split(",") if k.strip()]
        try:
            self.SAFETY_THRESHOLD = int(os.getenv("SAFETY_THRESHOLD", "60"))
        except ValueError:
            self.SAFETY_THRESHOLD = 60
        self.ENABLE_FACT_CHECK = os.getenv("ENABLE_FACT_CHECK", "True").lower() == "true"
        if not os.path.exists(self.LOG_DIR):
            os.makedirs(self.LOG_DIR)


config = Config()