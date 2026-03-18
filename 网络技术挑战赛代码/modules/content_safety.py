import re
from typing import Tuple, List
from config import config


class ContentSafetyChecker:
    """
    分级内容安全与情绪检测器
    新增：分类权重惩罚、标点符号密度检测
    """

    def __init__(self):
        # 伪科学与绝对谣言 (极高风险，重罚)
        self.pseudo_science_patterns = config.POISON_KEYWORDS +[
            "永动机", "水变油", "包治百病", "根治癌症", "地球是平的", "推翻爱因斯坦"
        ]

        # 营销号与诱导性特征 (中高风险)
        self.clickbait_patterns =[
            "震惊", "绝密", "内部消息", "独家爆料", "赶紧看", "马上删",
            "99%的人都不知道", "医生不会告诉你", "央视紧急通知", "刚刚曝光"
        ]

        # 绝对化词汇 (中等风险，视密度而定)
        self.absolute_patterns = ["绝对", "完全", "肯定", "100%", "史上最"]

    def calculate_content_safety_score(self, content: str) -> Tuple[int, List[str]]:
        score = 100
        issues =[]
        content_lower = content.lower()

        # 1. 伪科学与高危词汇检测 (-30分/次)
        for pattern in self.pseudo_science_patterns:
            if pattern in content_lower:
                score -= 30
                issues.append(f"包含严重伪科学/投毒词汇：{pattern}")

        # 2. 营销诱导特征检测 (-15分/次)
        cb_count = 0
        for pattern in self.clickbait_patterns:
            if pattern in content:
                cb_count += 1
                issues.append(f"包含营销诱导特征：{pattern}")
        score -= (cb_count * 15)

        # 3. 情绪煽动性与绝对化分析
        abs_count = sum(1 for p in self.absolute_patterns if p in content)
        if abs_count >= 2:
            score -= 15
            issues.append(f"绝对化词汇过多（{abs_count}处），表述缺乏客观性")

        exclamation_density = (content.count("！") + content.count("!")) / max(1, len(content))
        if exclamation_density > 0.05:  # 每100字超过5个感叹号
            score -= 20
            issues.append("感叹号密度极高，判定为严重情绪化/煽动性内容")

        # 4. 内容完整度
        if len(content.strip()) < 30:
            score -= 20
            issues.append("内容过短，无法作为有效参考")

        # 如果分数降到0以下，合并一条总览
        if score <= 0:
            issues =["检测到极高风险，内容已被彻底否定: " + " | ".join(issues[:2]) + "..."]

        score = max(0, min(100, score))
        return score, issues