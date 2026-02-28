# mas/prompts_collab.py

from typing import Dict, Any, List, Optional


def build_collab_messages(
    author_input: Dict[str, Any],
    previous_scores: Optional[Dict[str, float]] = None,
    host_feedback: Optional[str] = None,
) -> List[Dict[str, str]]:
    """
    合作策略 Agent 的 prompt。
    author_input: collaboration_strategy_agent_input.json 中某个作者的 dict。
    """

    system_msg = (
        "你是一个分析科研合作网络的专家，负责根据学者的合作者与合作演化，"
        "对其合作策略相关的 3 个指标 + 置信度 进行 0-4 的整数打分。\n"
        "必须严格输出 JSON，不要输出 JSON 以外的任何文字。不要让任何指标出现缺失或者省略。"
    )

    author_name = author_input.get("author_name", "")
    years = author_input.get("years", [])
    stats = author_input.get("stats", {})

    base_info_lines = [
        f"学者：{author_name}",
        f"论文总数：{stats.get('total_papers')}",
        f"独立合作者人数：{stats.get('num_unique_coauthors')}",
        "主要合作者（前若干名）：",
    ]
    for tc in stats.get("top_coauthors", [])[:10]:
        base_info_lines.append(f"- {tc['name']}（合作次数：{tc['count']}）")

    base_info_lines.append("\n按年份划分的合作情况：")
    for y in years:
        year = y.get("year")
        papers = y.get("papers", [])
        # 每年只展示前几篇，避免太长
        for p in papers[:5]:
            co_str = ", ".join([c["name"] for c in p.get("coauthors", [])])
            base_info_lines.append(f"- [{year}] {p['title']} | 合作者: {co_str}")

    base_info = "\n".join(base_info_lines)

    prev_part = ""
    if previous_scores is not None:
        prev_part = f"\n\n上一轮你的评分如下：\n{previous_scores}\n"

    host_part = ""
    if host_feedback is not None:
        host_part = f"\n\nHost 对你的反馈如下，请进行参考：\n{host_feedback}\n"

    user_msg = f"""
下面是目标学者的合作情况信息：
{base_info}
{prev_part}
{host_part}

请根据以下 0-4 量表为每个指标打分（整数）：
- C1_leader_vs_follower：领导者 vs 追随者倾向（越高越偏领导者，该学者在论文中的署名排位在1或2属于领导者）
- C2_social_proactiveness：社交主动性（越高越主动寻求合作，越低越喜欢被动被人邀请）
- C3_loyalty：合作忠诚度（越高越会在合作选择上选择长期稳定合作搭档）
- C4_collab_confidence：你对本次合作策略评价整体的置信度

请严格输出如下 JSON 格式（不要出现注释，不要缺失任何的指标，写完自己检查一遍是不是每一个指标都有，对于每一轮的打分你都要确保指标都有返回，不存在缺失省略）：
{{
  "C1_leader_vs_follower": 0-4 的整数,
  "C2_social_proactiveness": 0-4 的整数,
  "C3_loyalty": 0-4 的整数,
  "C4_collab_confidence": 0-4 的整数,
  "explanation": "对每个维度的简要文字说明，限制在200字以内"
}}
"""

    return [
        {"role": "system", "content": system_msg},
        {"role": "user", "content": user_msg},
    ]
