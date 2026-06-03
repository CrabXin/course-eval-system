"""
Ollama 集成：从评语集合中提取高频关键词

调用本地 qwen:7b（http://localhost:11434）。
为保证健壮性：Ollama 不可用 / 返回无法解析时，自动降级为 jieba 词频统计，
主流程不会因为 AI 服务异常而失败。
"""
import json
import re
from collections import Counter

import requests

from config import Config

# 关键词降级统计时使用的停用词
STOPWORDS = set("""
的 了 和 是 在 我 有 也 不 都 很 就 与 及 这 那 你 他 她 它 我们 他们 课程 老师 这门
非常 比较 觉得 感觉 一个 一些 没有 可以 但是 因为 所以 如果 而且 还有 一点 真的
""".split())


def _call_ollama(prompt: str) -> str:
    """调用 Ollama /api/generate，返回模型纯文本输出。"""
    url = f"{Config.OLLAMA_BASE_URL}/api/generate"
    payload = {
        "model": Config.OLLAMA_MODEL,
        "prompt": prompt,
        "stream": False,
        "options": {"temperature": 0.2},
    }
    resp = requests.post(url, json=payload, timeout=Config.OLLAMA_TIMEOUT)
    resp.raise_for_status()
    return resp.json().get("response", "").strip()


def analyze_sentiment(text: str):
    """
    对单条评语做情感分类，返回 'positive' / 'neutral' / 'negative'。
    - 空文本返回 None（无评语不计入情感统计）
    - Ollama 不可用 / 解析失败也返回 None，便于之后用管理员批量接口重试
    """
    text = (text or "").strip()
    if not text:
        return None

    prompt = f"""你是一个中文情感分析助手。请判断下面这段课程评价的情感倾向，
只能从 positive（正面）、neutral（中性）、negative（负面）三者中选择一个，
只输出该英文单词本身，不要任何解释或标点。

评价内容：「{text}」

情感倾向："""

    try:
        result = _call_ollama(prompt).lower()
        if "positive" in result or "正面" in result:
            return "positive"
        if "negative" in result or "负面" in result:
            return "negative"
        if "neutral" in result or "中性" in result:
            return "neutral"
        return "neutral"
    except Exception as e:
        print(f"[ollama] 情感分析失败（稍后可批量重试）：{e}")
        return None


def _fallback_keywords(comments, topn):
    """降级方案：jieba 分词 + 词频统计"""
    try:
        import jieba
    except ImportError:
        jieba = None

    counter = Counter()
    for text in comments:
        if not text:
            continue
        words = jieba.cut(text) if jieba else re.findall(r"[一-龥]+", text)
        for w in words:
            w = w.strip()
            if len(w) < 2 or w in STOPWORDS:
                continue
            counter[w] += 1
    return [{"word": w, "count": c} for w, c in counter.most_common(topn)]


def extract_keywords(comments, topn: int = 15):
    """
    从评语列表中提取关键词，返回 [{"word": 词, "count": 频次}, ...]。
    优先用 Ollama 做语义级提炼；失败则降级到 jieba 词频。
    """
    comments = [c for c in comments if c and c.strip()]
    if not comments:
        return []

    # 拼接评语（限制长度，避免 prompt 过长）
    joined = "\n".join(f"- {c}" for c in comments[:200])
    prompt = f"""你是一个中文文本分析助手。下面是某门课程的学生评价，请提炼出最能代表整体反馈的
{topn} 个关键词或短语（每个 2-6 个字），并按重要性从高到低排序。
只输出一个 JSON 数组，形如 ["讲解清晰","作业偏多"]，不要输出任何解释。

评价内容：
{joined}

关键词 JSON 数组："""

    try:
        raw = _call_ollama(prompt)
        # 从输出中截取 JSON 数组部分
        match = re.search(r"\[.*\]", raw, re.S)
        if not match:
            raise ValueError("未能从模型输出解析出 JSON 数组")
        words = json.loads(match.group(0))
        words = [str(w).strip() for w in words if str(w).strip()][:topn]
        if not words:
            raise ValueError("模型返回空关键词")
        # Ollama 不提供频次，用排名倒序作为权重，便于前端词云
        n = len(words)
        return [{"word": w, "count": n - i} for i, w in enumerate(words)]
    except Exception as e:
        print(f"[ollama] 关键词提取失败，降级为 jieba：{e}")
        return _fallback_keywords(comments, topn)
