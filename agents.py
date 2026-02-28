# mas/agents.py

import json
from typing import Dict, Any, Optional

from .qwen_client import call_qwen
from .schemas import AgentScores, HostFeedback
from .prompts_research import build_research_style_messages
from .prompts_collab import build_collab_messages
from .prompts_rhythm import build_rhythm_messages
from .prompts_host import build_host_messages



def _parse_json_reply(raw_text: str) -> Dict[str, Any]:
    """
    千问输出有时会包一层 ```json ... ```，这里做一个简单处理。
    """
    text = raw_text.strip()
    if text.startswith("```"):
        # 去掉代码块包裹
        lines = text.splitlines()
        # 去掉第一行和最后一行（``` 或 ```json）
        if len(lines) >= 3:
            lines = lines[1:-1]
        text = "\n".join(lines).strip()

    try:
        data = json.loads(text)
    except json.JSONDecodeError as e:
        raise ValueError(f"解析千问 JSON 失败: {e}, 原始文本: {raw_text[:2000]}")

    return data


# ===== 研究风格 Agent =====

def call_research_style_agent(
    author_input: Dict[str, Any],
    previous_scores: Optional[Dict[str, float]] = None,
    host_feedback: Optional[str] = None,
    temperature: float = 0.3,
) -> AgentScores:
    messages = build_research_style_messages(author_input, previous_scores, host_feedback)
    raw = call_qwen(messages, temperature=temperature)
    data = _parse_json_reply(raw)

    scores = {}
    for key in [
        "F1_theory_innovation",
        "F2_method_conservatism",
        "F3_depth_vs_breadth",
        "F4_risk_taking",
        "F5_jumpiness",
        "F6_independence",
        "F7_style_confidence",
    ]:
        if key in data:
            scores[key] = float(data[key])

    explanation = data.get("explanation", "")
    return AgentScores(scores=scores, explanation=explanation)


# ===== 合作策略 Agent =====

def call_collab_agent(
    author_input: Dict[str, Any],
    previous_scores: Optional[Dict[str, float]] = None,
    host_feedback: Optional[str] = None,
    temperature: float = 0.3,
) -> AgentScores:
    messages = build_collab_messages(author_input, previous_scores, host_feedback)
    raw = call_qwen(messages, temperature=temperature)
    data = _parse_json_reply(raw)

    scores = {}
    for key in [
        "C1_leader_vs_follower",
        "C2_social_proactiveness",
        "C3_loyalty",
        "C4_collab_confidence",
    ]:
        if key in data:
            scores[key] = float(data[key])

    explanation = data.get("explanation", "")
    return AgentScores(scores=scores, explanation=explanation)


# ===== 工作节奏 Agent =====

def call_rhythm_agent(
    author_input: Dict[str, Any],
    previous_scores: Optional[Dict[str, float]] = None,
    host_feedback: Optional[str] = None,
    temperature: float = 0.3,
) -> AgentScores:
    messages = build_rhythm_messages(author_input, previous_scores, host_feedback)
    raw = call_qwen(messages, temperature=temperature)
    data = _parse_json_reply(raw)

    scores = {}
    for key in [
        "W1_rhythm_regular",
        "W2_multitask_preference",
        "W3_rhythm_confidence",
    ]:
        if key in data:
            scores[key] = float(data[key])

    explanation = data.get("explanation", "")
    return AgentScores(scores=scores, explanation=explanation)


# ===== Host Agent =====

def call_host_agent(
    author_name: str,
    research_scores: AgentScores,
    collab_scores: AgentScores,
    rhythm_scores: AgentScores,
    temperature: float = 0.3,
) -> HostFeedback:
    rs_dict = research_scores.to_dict()
    cs_dict = collab_scores.to_dict()
    wr_dict = rhythm_scores.to_dict()

    messages = build_host_messages(
        author_name=author_name,
        research_scores=rs_dict,
        collab_scores=cs_dict,
        rhythm_scores=wr_dict,
    )
    raw = call_qwen(messages, temperature=temperature)
    data = _parse_json_reply(raw)

    return HostFeedback(
        comments_for_research_style=data.get("comments_for_research_style", ""),
        comments_for_collab=data.get("comments_for_collab", ""),
        comments_for_rhythm=data.get("comments_for_rhythm", ""),
        global_comment=data.get("global_comment", ""),
    )
