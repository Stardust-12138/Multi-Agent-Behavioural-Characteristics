# mas/prompts_rhythm.py

from typing import Dict, Any, List, Optional


def build_rhythm_messages(
    author_input: Dict[str, Any],
    previous_scores: Optional[Dict[str, float]] = None,
    host_feedback: Optional[str] = None,
) -> List[Dict[str, str]]:
    """
    工作节奏 Agent 的 prompt。
    author_input: work_rhythm_agent_input.json 中某个作者的 dict。
    """

    system_msg = (
        "你是一个分析科研产出时间节奏的专家，负责根据学者各年的发文数量，"
        "对其工作节奏相关的 2 个指标 + 置信度 进行 0-4 的整数打分。\n"
        "必须严格输出 JSON，不要输出 JSON 以外的任何文字。不要让任何指标出现缺失或者省略。"
    )

    author_name = author_input.get("author_name", "")
    yearly_papers = author_input.get("yearly_papers", [])
    stats = author_input.get("stats", {})

    base_info_lines = [
        f"学者：{author_name}",
        f"总发文数：{stats.get('total_papers')}",
        f"活跃年份数：{stats.get('active_years')}",
        f"各活跃年份：{stats.get('years')}",
        "按年发文统计：",
    ]

    for yp in yearly_papers:
        year = yp.get("year")
        count = yp.get("paper_count")
        base_info_lines.append(f"- {year}: {count} 篇")

    base_info = "\n".join(base_info_lines)

    prev_part = ""
    if previous_scores is not None:
        prev_part = f"\n\n上一轮你的评分如下：\n{previous_scores}\n"

    host_part = ""
    if host_feedback is not None:
        host_part = f"\n\nHost 对你的反馈如下，请进行参考：\n{host_feedback}\n"

    user_msg = f"""
下面是目标学者的年度发文情况：
{base_info}
{prev_part}
{host_part}

请根据以下 0-4 量表为每个指标打分（整数）：
- W1_rhythm_regular：工作节奏规律性（越高越稳定，体现在文章发表年份是规律的，还是集中发表在某些年份）
- W2_multitask_preference：多任务处理偏好（越高越倾向并行处理多个任务，并行体现在一段时间产出很少几乎没有，某个时间集中产出多个文章，串行体现在文章一篇一篇完成发表）
- W3_rhythm_confidence：你对本次工作节奏评价整体的置信度

请严格输出如下 JSON 格式（不要出现注释，不要缺失任何的指标，写完自己检查一遍是不是每一个指标都有，对于每一轮的打分你都要确保指标都有返回，不存在缺失省略）：
{{
  "W1_rhythm_regular": 0-4 的整数,
  "W2_multitask_preference": 0-4 的整数,
  "W3_rhythm_confidence": 0-4 的整数,
  "explanation": "对每个维度的简要文字说明，限制在200字以内"
}}
"""

    return [
        {"role": "system", "content": system_msg},
        {"role": "user", "content": user_msg},
    ]
