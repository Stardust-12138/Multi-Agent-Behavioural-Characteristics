# mas/schemas.py
from __future__ import annotations

from dataclasses import dataclass, field, asdict
from typing import Dict, List, Any


# ====== 常量：指标名定义（后面所有模块都统一用这些 key） ======

RESEARCH_STYLE_KEYS = [
    "F1_theory_innovation",
    "F2_method_conservatism",
    "F3_depth_vs_breadth",
    "F4_risk_taking",
    "F5_jumpiness",
    "F6_independence",
    "F7_style_confidence",
]

COLLAB_STRATEGY_KEYS = [
    "C1_leader_vs_follower",
    "C2_social_proactiveness",
    "C3_loyalty",
    "C4_collab_confidence",
]

WORK_RHYTHM_KEYS = [
    "W1_rhythm_regular",
    "W2_multitask_preference",
    "W3_rhythm_confidence",
]

ALL_METRIC_KEYS = (
    RESEARCH_STYLE_KEYS + COLLAB_STRATEGY_KEYS + WORK_RHYTHM_KEYS
)


# ====== 基本数据结构定义 ======

@dataclass
class AgentScores:
    """
    存放某个 Agent 在单轮对一个作者的打分结果：
    - scores: 指标名 -> 0–4 分数
    - explanation: 文字解释（千问输出）
    """
    scores: Dict[str, float]
    explanation: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return {
            "scores": self.scores,
            "explanation": self.explanation,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "AgentScores":
        scores = data.get("scores", {})
        explanation = data.get("explanation", "")
        return cls(scores=dict(scores), explanation=explanation)


@dataclass
class HostFeedback:
    """
    Host 对三个 Agent 的反馈。
    """
    comments_for_research_style: str
    comments_for_collab: str
    comments_for_rhythm: str
    global_comment: str

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "HostFeedback":
        return cls(
            comments_for_research_style=data.get("comments_for_research_style", ""),
            comments_for_collab=data.get("comments_for_collab", ""),
            comments_for_rhythm=data.get("comments_for_rhythm", ""),
            global_comment=data.get("global_comment", ""),
        )


@dataclass
class MasRoundResult:
    """
    单个作者在某一轮的完整 MAS 结果：
    - round_index: 第几轮（从 1 开始）
    - 三个 Agent 的打分
    - Host 的反馈
    """
    round_index: int
    research_style: AgentScores
    collab_strategy: AgentScores
    work_rhythm: AgentScores
    host: HostFeedback

    def to_dict(self) -> Dict[str, Any]:
        return {
            "round_index": self.round_index,
            "research_style": self.research_style.to_dict(),
            "collab_strategy": self.collab_strategy.to_dict(),
            "work_rhythm": self.work_rhythm.to_dict(),
            "host": self.host.to_dict(),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "MasRoundResult":
        return cls(
            round_index=int(data.get("round_index", 0)),
            research_style=AgentScores.from_dict(data.get("research_style", {})),
            collab_strategy=AgentScores.from_dict(data.get("collab_strategy", {})),
            work_rhythm=AgentScores.from_dict(data.get("work_rhythm", {})),
            host=HostFeedback.from_dict(data.get("host", {})),
        )


@dataclass
class AuthorMasResult:
    """
    单个作者在所有轮次中的 MAS 结果。
    """
    author_id: int
    author_name: str
    rounds: List[MasRoundResult] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "author_id": self.author_id,
            "author_name": self.author_name,
            "rounds": [r.to_dict() for r in self.rounds],
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "AuthorMasResult":
        rounds_data = data.get("rounds", [])
        return cls(
            author_id=int(data.get("author_id")),
            author_name=data.get("author_name", ""),
            rounds=[MasRoundResult.from_dict(r) for r in rounds_data],
        )

    def get_final_scores(self) -> Dict[str, float]:
        """
        获取该作者在“最后一轮”的所有 F/C/W 指标分数。
        """
        if not self.rounds:
            return {}
        last = self.rounds[-1]
        scores: Dict[str, float] = {}
        scores.update(last.research_style.scores)
        scores.update(last.collab_strategy.scores)
        scores.update(last.work_rhythm.scores)
        return scores

    def get_scores_for_round(self, round_index: int) -> Dict[str, float]:
        """
        获取该作者在指定轮数的所有 F/C/W 指标分数。
        如果该轮不存在，返回 {}。
        """
        for r in self.rounds:
            if r.round_index == round_index:
                scores: Dict[str, float] = {}
                scores.update(r.research_style.scores)
                scores.update(r.collab_strategy.scores)
                scores.update(r.work_rhythm.scores)
                return scores
        return {}
