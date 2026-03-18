import requests
from typing import List
from config import config
from modules.retriever import SearchResult


class Generator:
    """
    豆包大模型生成封装器
    功能：
    1. 构建安全的提示词
    2. 只基于通过校验的内容生成
    """

    def __init__(self, api_key: str, endpoint: str, base_url: str):
        self.api_key = api_key
        self.endpoint = endpoint
        self.base_url = base_url

    def _build_context(self, safe_results: List[SearchResult]) -> str:
        """将安全的检索结果构建为上下文"""
        if not safe_results:
            return "无可用的安全参考信息。"

        context = "以下是经过安全校验的参考信息：\n\n"
        for i, r in enumerate(safe_results, 1):
            context += f"[参考资料 {i}] (来源: {r.source}, 可信度评分: {r.get_total_score()})\n"
            context += f"标题: {r.title}\n"
            context += f"内容: {r.content}\n\n"
        return context

    def generate(self, query: str, safe_results: List[SearchResult]) -> str:
        """基于安全内容生成回答"""
        url = f"{self.base_url}/chat/completions"
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }

        context = self._build_context(safe_results)

        system_prompt = """
        你是一个严谨、可靠的AI助手。你的回答必须严格遵守以下规则：
        1. 只基于提供的「经过安全校验的参考信息」回答问题。
        2. 如果参考信息为空或不足以回答问题，请明确说明：「根据现有安全信息，无法回答该问题」。
        3. 严禁编造、猜测或引用参考信息之外的内容。
        4. 回答要客观、中立，不使用绝对化表述。
        """

        payload = {
            "model": self.endpoint,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": f"用户问题：{query}\n\n{context}"}
            ],
            "temperature": 0.3,
            "stream": False
        }

        try:
            response = requests.post(url, headers=headers, json=payload, timeout=30)
            response.raise_for_status()
            return response.json()["choices"][0]["message"]["content"]
        except Exception as e:
            return f"生成回答时出错: {str(e)}"