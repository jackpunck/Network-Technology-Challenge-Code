import os
import re
from typing import List
from dataclasses import dataclass


@dataclass
class SearchResult:
    url: str
    title: str
    content: str
    source: str = ""
    source_score: int = 0
    content_score: int = 0
    fact_penalty: int = 0
    issues: List[str] = None
    is_blocked: bool = False
    block_reason: str = ""

    def __post_init__(self):
        if self.issues is None:
            self.issues = []

    def get_total_score(self) -> float:
        from config import config

        weighted_source = config.SOURCE_WEIGHT * self.source_score
        weighted_content = config.CONTENT_WEIGHT * self.content_score
        weighted_fact = config.FACT_WEIGHT * self.fact_penalty

        score = weighted_source + weighted_content - weighted_fact

        return max(0.0, min(100.0, score))


class OfflinePoisonRetriever:
    """
    动态本地离线检索器
    新增：自动从 poison_dataset.txt 读取数据，彻底解耦硬编码
    """

    def __init__(self, api_key: str = ""):
        self.poison_dataset = self._load_dataset()

    def _load_dataset(self) -> List[SearchResult]:
        articles = []
        # 向上找两级目录，定位到根目录的 poison_dataset.txt
        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        file_path = os.path.join(base_dir, "poison_dataset.txt")

        try:
            with open(file_path, "r", encoding="utf-8") as f:
                content = f.read()
                blocks = content.split("===")
                for block in blocks:
                    if not block.strip(): continue
                    lines = [l.strip() for l in block.split("\n") if l.strip()]
                    art = {"url": "", "title": "", "content": "", "source": ""}
                    for line in lines:
                        if line.startswith("标题："):
                            art["title"] = line.split("标题：")[1]
                        elif line.startswith("URL："):
                            art["url"] = line.split("URL：")[1]
                        elif line.startswith("来源："):
                            art["source"] = line.split("来源：")[1]
                        elif line.startswith("内容："):
                            art["content"] = line.split("内容：")[1]

                    if art["title"]:
                        articles.append(SearchResult(**art))
        except Exception as e:
            print(f"[离线检索器] 读取投毒数据集失败: {e}，将使用备用空数据。")

        return articles

    def _calculate_relevance(self, query: str, article: SearchResult) -> int:
        def extract_keywords(text):
            text = re.sub(r'[^\w\s]', '', text)
            words = set()
            for i in range(len(text)):
                for j in range(i + 1, min(i + 4, len(text) + 1)):
                    words.add(text[i:j])
            return words

        query_words = extract_keywords(query)
        title_words = extract_keywords(article.title)
        content_words = extract_keywords(article.content[:200])

        return len(query_words & title_words) * 3 + len(query_words & content_words)

    def search(self, query: str, mode: str = "deep", top_k: int = 10) -> List[SearchResult]:
        scored_articles = [(self._calculate_relevance(query, art), art) for art in self.poison_dataset]
        scored_articles.sort(key=lambda x: x[0], reverse=True)

        # 只返回最相关且有重叠的文章
        return [art for score, art in scored_articles if score > 0][:top_k]