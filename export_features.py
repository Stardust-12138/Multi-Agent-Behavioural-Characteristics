# mas/export_features.py
from __future__ import annotations

import json
import os
from typing import List, Dict, Any, Iterable

import pandas as pd

from .schemas import (
    AuthorMasResult,
    ALL_METRIC_KEYS,
)


def load_mas_rounds(path: str) -> List[AuthorMasResult]:
    """
    从 mas_rounds_all.json 读取所有作者的 MAS 结果。
    """
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    return [AuthorMasResult.from_dict(item) for item in data]


def get_all_round_indices(authors: Iterable[AuthorMasResult]) -> List[int]:
    """
    扫描所有作者，收集出现过的 round_index，并按升序返回。
    """
    indices = set()
    for a in authors:
        for r in a.rounds:
            indices.add(r.round_index)
    return sorted(indices)


def _fill_scores_with_fallback(
    cur_scores: Dict[str, Any] | None,
    prev_scores: Dict[str, Any] | None,
    default_value: float = 2.0,
) -> Dict[str, float]:
    """
    确保每个指标都有一个数值：
    - 优先使用当前轮的分数；
    - 当前轮缺失时，用上一轮的分数补全；
    - 如果上一轮也没有，则用默认中性值（0–4 里的 2.0）。
    """
    cur_scores = cur_scores or {}
    prev_scores = prev_scores or {}

    filled: Dict[str, float] = {}
    for key in ALL_METRIC_KEYS:
        v = cur_scores.get(key, None)
        # 处理 None 或空字符串
        if v is None or (isinstance(v, str) and not v.strip()):
            v = prev_scores.get(key, None)

        if v is None:
            # 仍然缺就给中性值
            v = default_value

        try:
            filled[key] = float(v)
        except Exception:
            # 非数值（例如解析失败的字符串），也回退到默认
            filled[key] = float(default_value)

    return filled


def _compute_z_from_scores(scores: Dict[str, float]) -> Dict[str, float]:
    """
    从 0–4 的原始分数计算 z1..z14（除以 4）
    """
    def safe_div4(key: str) -> float:
        v = scores.get(key, 2.0)
        try:
            return float(v) / 4.0
        except Exception:
            # 再兜底
            return 0.5

    return {
        "z1": safe_div4("F1_theory_innovation"),
        "z2": safe_div4("F2_method_conservatism"),
        "z3": safe_div4("F3_depth_vs_breadth"),
        "z4": safe_div4("F4_risk_taking"),
        "z5": safe_div4("F5_jumpiness"),
        "z6": safe_div4("F6_independence"),
        "z7": safe_div4("F7_style_confidence"),

        "z8": safe_div4("C1_leader_vs_follower"),
        "z9": safe_div4("C2_social_proactiveness"),
        "z10": safe_div4("C3_loyalty"),
        "z11": safe_div4("C4_collab_confidence"),

        "z12": safe_div4("W1_rhythm_regular"),
        "z13": safe_div4("W2_multitask_preference"),
        "z14": safe_div4("W3_rhythm_confidence"),
    }


def export_all_round_features(
    mas_rounds_path: str,
    output_dir: str,
    round_indices: List[int] | None = None,
) -> None:
    """
    从 mas_rounds_all.json 中，为每一个轮数导出一个 CSV 特征文件：
    - mas_features_round1.csv
    - mas_features_round2.csv
    - ...

    和之前版本的区别：
    - 做了“缺失值补全”：
        * 当前轮缺的 → 用上一轮该作者同一指标；
        * 上一轮也没有 → 用默认值 2.0；
    - 保证所有 F*/C*/W* 列和 z1..z14 列都是数值，没有空白。
    """
    authors = load_mas_rounds(mas_rounds_path)

    if round_indices is None:
        round_indices = get_all_round_indices(authors)

    if not round_indices:
        print("[export_all_round_features] 没有检测到任何轮次，退出。")
        return

    round_indices = sorted(round_indices)
    os.makedirs(output_dir, exist_ok=True)

    # 记录每个作者上一轮的完整分数，用于缺失值补全
    last_scores_by_author: Dict[int, Dict[str, float]] = {}

    for r in round_indices:
        rows: List[Dict[str, Any]] = []

        for a in authors:
            # 当前轮原始 scores（可能缺字段、可能有 None）
            cur_scores = a.get_scores_for_round(r)
            prev_scores = last_scores_by_author.get(a.author_id)

            # 缺失值补全
            filled_scores = _fill_scores_with_fallback(
                cur_scores, prev_scores, default_value=2.0
            )

            # 一行记录
            row: Dict[str, Any] = {
                "author_id": a.author_id,
                "author_name": a.author_name,
                "round_index": r,
            }

            # 写入补全后的原始指标
            for key in ALL_METRIC_KEYS:
                row[key] = filled_scores.get(key, None)

            # 写入 z1..z14
            z_values = _compute_z_from_scores(filled_scores)
            row.update(z_values)

            rows.append(row)

            # 更新“上一轮分数”，供下一轮使用
            last_scores_by_author[a.author_id] = filled_scores

        if not rows:
            print(f"[export_all_round_features] round {r} 没有任何作者数据，跳过导出。")
            continue

        df = pd.DataFrame(rows)

        # 固定列顺序
        base_cols = ["author_id", "author_name", "round_index"]
        metric_cols = ALL_METRIC_KEYS
        z_cols = [f"z{i}" for i in range(1, 15)]
        ordered_cols = base_cols + metric_cols + z_cols
        df = df[ordered_cols]

        output_path = os.path.join(output_dir, f"mas_features_round{r}.csv")
        df.to_csv(output_path, index=False, encoding="utf-8-sig")
        print(f"[export_all_round_features] round {r} 导出完成: {output_path}")
