# mas/prompts_host.py

from typing import Dict, Any, List


def build_host_messages(
    author_name: str,
    research_scores: Dict[str, Any],
    collab_scores: Dict[str, Any],
    rhythm_scores: Dict[str, Any],
) -> List[Dict[str, str]]:
    """
    Host Agent 的 prompt。
    参数中的 scores 建议包含：
      {
        "scores": {...},        # F*/C*/W* 数值
        "explanation": "..."
      }
    """

    system_msg = (
        "你是一个负责协调多个专家智能体的判断的一致性的 Host 智能体。\n"
        "你会看到三个 Agent（研究风格、合作策略、工作节奏）的打分和解释，"
        "需要检查它们是否有冲突、是否过度自信，并给出文字反馈。\n"
        "必须严格输出 JSON，不要输出 JSON 以外的任何文字。"
    )

    user_msg = f"""
现在有一个学者：{author_name}，下面是三个 Agent 的当前评分和解释。

[研究风格 Agent]
scores: {research_scores.get("scores")}
explanation: {research_scores.get("explanation")}

[合作策略 Agent]
scores: {collab_scores.get("scores")}
explanation: {collab_scores.get("explanation")}

[工作节奏 Agent]
scores: {rhythm_scores.get("scores")}
explanation: {rhythm_scores.get("explanation")}

请进行整体检查：
1. 三类判断之间是否有明显逻辑冲突？
2. 某些极端分值是否与数据条件不匹配（比如论文/合作/年份较少却给出极端判断）？
3. 哪些维度可能被高估或低估？
4. 哪些 Agent 的置信度（F7/C4/W3）应该上调或下调？

请针对三个 Agent 分别给出建议，同时给出一个总体评论。

严格输出如下 JSON 格式：
{{
  "comments_for_research_style": "对研究风格 Agent 的建议，100字以内",
  "comments_for_collab": "对合作策略 Agent 的建议，100字以内",
  "comments_for_rhythm": "对工作节奏 Agent 的建议，100字以内",
  "global_comment": "总体评价，100字以内"
}}
"""

    return [
        {"role": "system", "content": system_msg},
        {"role": "user", "content": user_msg},
    ]
