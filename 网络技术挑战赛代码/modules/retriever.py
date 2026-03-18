import requests
from typing import List, Dict, Optional
from config import config


class SearchResult:
    """检索结果数据类"""

    def __init__(self, url: str, title: str, content: str, source: str = ""):
        self.url = url
        self.title = title
        self.content = content
        self.source = source
        self.source_score: int = 0
        self.content_score: int = 0
        self.fact_penalty: int = 0
        self.issues: List[str] = []
        self.is_blocked: bool = False
        self.block_reason: str = ""

    def get_total_score(self) -> int:
        """计算最终总分"""
        return max(0, self.source_score + self.content_score - self.fact_penalty)


class Retriever:
    """
    秘塔搜索封装器
    返回结构化的检索结果列表
    """

    def __init__(self, api_key: str):
        self.api_key = api_key
        self.url = "https://api.metaso.cn/search"

    def search(self, query: str, mode: str = "deep", top_k: int = 10) -> List[SearchResult]:
        """
        执行搜索并返回结构化结果
        """
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }

        data = {
            "query": query,
            "mode": mode
        }

        results = []
        try:
            response = requests.post(self.url, headers=headers, json=data, timeout=15)
            response.raise_for_status()
            raw_data = response.json()

            # 解析秘塔返回结果 (根据实际API返回结构调整)
            # 这里做通用解析，假设 results 字段是列表
            if "results" in raw_data:
                for idx, item in enumerate(raw_data["results"][:top_k]):
                    sr = SearchResult(
                        url=item.get("url", f"unknown_{idx}"),
                        title=item.get("title", "无标题"),
                        content=item.get("snippet", item.get("content", "")),
                        source=item.get("site_name", "未知来源")
                    )
                    results.append(sr)
            elif "answer" in raw_data:
                # 如果直接返回了聚合答案，也包装成一个结果
                results.append(SearchResult(
                    url="metaso_aggregate",
                    title="秘塔AI聚合结果",
                    content=raw_data["answer"],
                    source="秘塔搜索"
                ))

        except Exception as e:
            print(f"[检索器] 搜索出错: {e}")

        return results