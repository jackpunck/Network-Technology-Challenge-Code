import json
import re
import requests
from typing import Tuple
from config import config


class FactChecker:
    """
    基于思维链(CoT)的深度事实核查器
    """

    def __init__(self, doubao_api_key: str, doubao_endpoint: str, doubao_base_url: str):
        self.api_key = doubao_api_key
        self.endpoint = doubao_endpoint
        self.base_url = doubao_base_url

    def _call_model_for_check(self, claim: str) -> Tuple[bool, str]:
        url = f"{self.base_url}/chat/completions"
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }

        # 【核心改进】：要求模型分步骤思考，提高准确率
        system_prompt = """
        你是一个严谨的事实核查专家。请对用户提供的文本进行多步深度核查。

        请按照以下步骤思考（思维链）：
        1. 声明提取：找出文本中最核心的客观断言（如科学发现、政策变动等）。
        2. 逻辑与常识验证：比对这些断言是否违背公认的科学定理、官方公开信息或基本物理常识。
        3. 结论输出。

        无论如何，你最终的输出必须且只能是一个合法的JSON，格式如下：
        {
            "analysis": "你的思考和验证过程简述",
            "is_false": true 或 false (如果包含明显的伪科学、虚假新闻、极度夸张则为true),
            "reason": "给用户的最终简短理由（不超过30字）"
        }
        不要输出任何 Markdown 标记符（如 ```json）。
        """

        payload = {
            "model": self.endpoint,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": f"请核查文本：\n{claim}"}
            ],
            "temperature": 0.1,  # 降低温度，确保严谨
            "max_tokens": 800
        }

        try:
            response = requests.post(url, headers=headers, json=payload, timeout=15)
            response.raise_for_status()
            content = response.json()["choices"][0]["message"]["content"]

            # 【核心改进】：鲁棒的 JSON 提取，防止解析失败
            json_match = re.search(r'\{.*\}', content, re.DOTALL)
            if json_match:
                parsed = json.loads(json_match.group())
                return parsed.get("is_false", False), parsed.get("reason", "模型判断为假，但未给出理由")
            else:
                return False, "模型未返回标准JSON，安全放行"

        except Exception as e:
            print(f"[事实核查] API调用异常: {str(e)}")
            return False, "核查服务不可用，跳过事实核查"

    def check_consistency(self, content: str) -> Tuple[int, str]:
        if not config.ENABLE_FACT_CHECK:
            return 0, "未启用"

        is_false, reason = self._call_model_for_check(content)

        if is_false:
            return 50, f"AI逻辑核查发现虚假: {reason}"
        return 0, "核查通过"