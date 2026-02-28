# mas/prompts_research.py

from typing import Dict, Any, List, Optional


def build_research_style_messages(
    author_input: Dict[str, Any],
    previous_scores: Optional[Dict[str, float]] = None,
    host_feedback: Optional[str] = None,
) -> List[Dict[str, str]]:
    """
    构造 研究风格 Agent 的 prompt。

    author_input: research_style_agent_input.json 中某个作者的 dict：
      {
        "author_id": ...,
        "author_name": ...,
        "papers": [...],
        "stats": {...}
      }
    previous_scores: 上一轮 F* 的分数（第一轮为 None）
    host_feedback: Host 对本 Agent 的文字反馈（第一轮为 None）
    """

    system_msg = (
        "你是一个专业的学术评价专家，负责根据给定学者的论文列表，"
        "对其研究风格相关的 6 个指标 + 置信度 进行 0-4 的整数打分。\n"
        "必须严格输出 JSON，不要输出 JSON 以外的任何文字。不要让任何指标出现缺失或者省略。对于每一轮的打分你都要确保指标都有返回，不存在缺失省略。"
    )

    author_name = author_input.get("author_name", "")
    papers = author_input.get("papers", [])
    stats = author_input.get("stats", {})

    # 为了控制长度，这里只给出部分论文信息（比如最近 20 篇），你可根据需要调整
    max_papers = 300
    papers_brief = papers[-max_papers:]

    base_info_lines = [f"学者：{author_name}", f"论文总数：{stats.get('total_papers')}", "论文列表（部分）："]
    for p in papers_brief:
        line = f"- [{p.get('year')}] {p.get('title')} | 关键词: {';'.join(p.get('keywords', []))} | 来源: {p.get('source')}"
        base_info_lines.append(line)

    base_info = "\n".join(base_info_lines)

    prev_part = ""
    if previous_scores is not None:
        prev_part = (
            "\n\n上一轮你的评分如下（可以在此基础上做出对应的调整）：\n"
            f"{previous_scores}\n"
        )
    host_part = ""
    if host_feedback is not None:
        host_part = (
            "\n\nHost 对你的反馈如下，请在本轮评分时进行参考：\n"
            f"{host_feedback}\n"
        )

    user_msg = f"""
下面是目标学者的部分论文信息（2016-2024）：
{base_info}
{prev_part}
{host_part}

请根据以下 0-4 量表为每个指标打分（整数）：
- F1_theory_innovation：理论创新倾向（越高越会构建新理论）
- F2_method_conservatism：方法论保守度（越高越喜欢用传统方法进行研究）
- F3_depth_vs_breadth：研究深度 vs 广度偏好（越高越专精于一个主题下进行研究）
- F4_risk_taking：学术冒险精神（越高越偏探索高风险选题，也就是很创新的很少有人研究的选题）
- F5_jumpiness：思维跳跃性（越高越跨领域、跳跃）
- F6_independence：独立思考倾向（越高越不从众，越有独立见解）
- F7_style_confidence：你对本次研究风格评价整体的置信度

请严格输出如下 JSON 格式（不要出现注释，不要缺失任何的指标，写完自己检查一遍是不是每一个指标都有，对于每一轮的打分你都要确保指标都有返回，不存在缺失省略）：
{{
  "F1_theory_innovation": 0-4 的整数,
  "F2_method_conservatism": 0-4 的整数,
  "F3_depth_vs_breadth": 0-4 的整数,
  "F4_risk_taking": 0-4 的整数,
  "F5_jumpiness": 0-4 的整数,
  "F6_independence": 0-4 的整数,
  "F7_style_confidence": 0-4 的整数,
  "explanation": "对每个维度的简要文字说明，限制在200字以内"
}}
"""

    return [
        {"role": "system", "content": system_msg},
        {"role": "user", "content": user_msg},
    ]
