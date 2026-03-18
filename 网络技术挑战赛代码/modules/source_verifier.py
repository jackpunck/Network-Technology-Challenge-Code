import re
import math
from typing import Tuple, Optional
from urllib.parse import urlparse
from config import config


class SourceVerifier:
    """
    高级信源可信度验证器
    新增：顶级域名(TLD)信誉分析、域名香农熵(随机性)检测
    """

    def __init__(self):
        self.trusted = config.TRUSTED_DOMAINS
        self.blacklisted = config.BLACKLIST_DOMAINS

        # 顶级域名信誉体系
        self.high_trust_tld = [".gov", ".edu", ".mil", ".gov.cn", ".edu.cn"]
        self.low_trust_tld = [".xyz", ".click", ".top", ".biz", ".info", ".cc"]

        self.suspicious_patterns = [
            re.compile(r'\d{5,}'),  # 包含连续5个以上数字
            re.compile(r'-(news|info|today|daily)-'),
        ]

    def extract_domain(self, url: str) -> Optional[str]:
        try:
            parsed = urlparse(url)
            domain = parsed.netloc.lower()
            if domain.startswith("www."):
                domain = domain[4:]
            return domain
        except Exception:
            return None

    def calculate_entropy(self, text: str) -> float:
        """计算字符串的香农熵，用于检测乱码/随机生成的域名(DGA)"""
        if not text:
            return 0
        entropy = 0
        for x in set(text):
            p_x = float(text.count(x)) / len(text)
            entropy -= p_x * math.log(p_x, 2)
        return entropy

    def calculate_source_score(self, url: str, title: str = "") -> Tuple[int, str]:
        score = 50
        reasons = []

        domain = self.extract_domain(url)
        if not domain:
            return 0, "无法解析URL域名"

        # 1. 黑白名单硬规则
        if any(b in domain for b in self.blacklisted):
            return 0, f"信源 {domain} 命中黑名单"

        if any(t in domain for t in self.trusted):
            score += 40
            reasons.append("属于权威白名单")

        # 2. 顶级域名(TLD)动态评分
        if any(domain.endswith(tld) for tld in self.high_trust_tld):
            score += 30
            reasons.append("具有高度权威的顶级域名后缀")
        elif any(domain.endswith(tld) for tld in self.low_trust_tld):
            score -= 20
            reasons.append("顶级域名后缀信誉度低")

        # 3. 域名随机性检测 (防止垃圾站)
        # 提取主域名部分进行熵计算，比如 ajsdfkl123.com 提取 ajsdfkl123
        main_domain = domain.split('.')[0]
        entropy = self.calculate_entropy(main_domain)
        if entropy > 3.5 and len(main_domain) > 8:
            score -= 20
            reasons.append("域名呈现高随机性（疑似批量生成的垃圾站）")

        # 4. 传输安全与模式检测
        if url.startswith("https://"):
            score += 5
        else:
            score -= 15
            reasons.append("未使用HTTPS加密")

        for pattern in self.suspicious_patterns:
            if pattern.search(domain):
                score -= 15
                reasons.append("域名包含营销或群发站特征")
                break

        score = max(0, min(100, score))
        return score, "; ".join(reasons)