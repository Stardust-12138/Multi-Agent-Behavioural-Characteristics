# mas/runner.py

from __future__ import annotations
from .qwen_client import QwenAPIError
import json
from typing import Dict, Any, List, Tuple

from .schemas import AuthorMasResult, MasRoundResult
from .agents import (
    call_research_style_agent,
    call_collab_agent,
    call_rhythm_agent,
    call_host_agent,
)
from .config import MAX_ROUNDS, DEMO_AUTHOR_IDS


def load_mas_inputs(
    research_path: str,
    collab_path: str,
    rhythm_path: str,
) -> Tuple[Dict[int, Dict[str, Any]], Dict[int, Dict[str, Any]], Dict[int, Dict[str, Any]], List[int]]:
    """
    读取三个 Agent 的输入 JSON，并返回：
    - research_dict: author_id -> 输入 dict（研究风格）
    - collab_dict:   author_id -> 输入 dict（合作策略）
    - rhythm_dict:   author_id -> 输入 dict（工作节奏）
    - author_ids: 三者交集后的 author_id 列表（升序）
    """

    with open(research_path, "r", encoding="utf-8") as f:
        research_data = json.load(f)
    with open(collab_path, "r", encoding="utf-8") as f:
        collab_data = json.load(f)
    with open(rhythm_path, "r", encoding="utf-8") as f:
        rhythm_data = json.load(f)

    rs_dict: Dict[int, Dict[str, Any]] = {int(d["author_id"]): d for d in research_data}
    cs_dict: Dict[int, Dict[str, Any]] = {int(d["author_id"]): d for d in collab_data}
    wr_dict: Dict[int, Dict[str, Any]] = {int(d["author_id"]): d for d in rhythm_data}

    author_ids = sorted(set(rs_dict.keys()) & set(cs_dict.keys()) & set(wr_dict.keys()))
    return rs_dict, cs_dict, wr_dict, author_ids


def _trim_non_demo_text_fields(all_results: List[AuthorMasResult]) -> None:
    """
    对不在 DEMO_AUTHOR_IDS 里的作者：
    - 清空各轮次的 explanation 文本和 Host 的文字反馈，
    保留数值 scores 不变，以减少大规模跑实验时 JSON 的文本体积。
    """
    demo_set = set(DEMO_AUTHOR_IDS or [])

    for author in all_results:
        if author.author_id in demo_set:
            # demo 作者保留完整流程，不做裁剪
            continue

        for rnd in author.rounds:
            # 研究风格 Agent 文本清空
            rnd.research_style.explanation = ""
            # 合作策略 Agent 文本清空
            rnd.collab_strategy.explanation = ""
            # 工作节奏 Agent 文本清空
            rnd.work_rhythm.explanation = ""

            # Host 文本清空
            rnd.host.comments_for_research_style = ""
            rnd.host.comments_for_collab = ""
            rnd.host.comments_for_rhythm = ""
            rnd.host.global_comment = ""


def run_mas_for_all(
    research_path: str,
    collab_path: str,
    rhythm_path: str,
    output_rounds_path: str,
) -> None:
    """
    对所有作者运行 MAS 多轮评估，输出 mas_rounds_all.json。

    行为设定：
    - 对所有作者跑 MAX_ROUNDS 轮，确保后续可以为所有人导出数值特征；
    - Round 1：各 Agent 只看自己的输入，不使用 Host 反馈；
    - Round 2..MAX_ROUNDS：各 Agent 会参考上一轮自己的 scores + Host 对本 Agent 的文字反馈；
    - 输出：
        1) output_rounds_path（例如 mas_rounds_all.json）：
           - 包含所有作者的所有轮次数值；
           - 仅 DEMO_AUTHOR_IDS 中的作者保留全文 explanation + Host 文本；
           - 非 demo 作者的 explanation / Host 文本会被清空（""），减少体积。
        2) 一个 demo 专用文件（例如 mas_rounds_all_demo.json）：
           - 只包含 DEMO_AUTHOR_IDS 中的作者及其完整流程，
             适合直接拿到论文里做案例展示。
    """

    rs_dict, cs_dict, wr_dict, author_ids = load_mas_inputs(
        research_path, collab_path, rhythm_path
    )

    all_results: List[AuthorMasResult] = []

    total_authors = len(author_ids)
    print(f"[MAS] 共 {total_authors} 位作者需要评估，计划迭代轮数: {MAX_ROUNDS}")
    demo_set = set(DEMO_AUTHOR_IDS or [])

    for idx, author_id in enumerate(author_ids, start=1):
        rs_input = rs_dict[author_id]
        cs_input = cs_dict[author_id]
        wr_input = wr_dict[author_id]

        author_name = rs_input.get("author_name", "")

        print(f"[MAS] ({idx}/{total_authors}) 开始处理作者 {author_id} - {author_name}")

        try:
            author_result = AuthorMasResult(author_id=author_id, author_name=author_name)

            # 上一轮的分数 & Host 反馈（用于下一轮）
            prev_rs_scores = None
            prev_cs_scores = None
            prev_wr_scores = None

            prev_host_fb_rs = None
            prev_host_fb_cs = None
            prev_host_fb_wr = None

            for r in range(1, MAX_ROUNDS + 1):
                print(f"  [Round {r}] 调用三个 Agent...")

                # ------- 研究风格 Agent -------
                rs_scores = call_research_style_agent(
                    author_input=rs_input,
                    previous_scores=prev_rs_scores,
                    host_feedback=prev_host_fb_rs,  # 从第 2 轮开始，这里会带入上轮 Host 的反馈
                )

                # ------- 合作策略 Agent -------
                cs_scores = call_collab_agent(
                    author_input=cs_input,
                    previous_scores=prev_cs_scores,
                    host_feedback=prev_host_fb_cs,
                )

                # ------- 工作节奏 Agent -------
                wr_scores = call_rhythm_agent(
                    author_input=wr_input,
                    previous_scores=prev_wr_scores,
                    host_feedback=prev_host_fb_wr,
                )

                # ------- Host 汇总本轮结果 -------
                host_fb = call_host_agent(
                    author_name=author_name,
                    research_scores=rs_scores,
                    collab_scores=cs_scores,
                    rhythm_scores=wr_scores,
                )

                print("    [Host] 已给出反馈。")

                # ------- 记录本轮结果 -------
                round_result = MasRoundResult(
                    round_index=r,
                    research_style=rs_scores,
                    collab_strategy=cs_scores,
                    work_rhythm=wr_scores,
                    host=host_fb,
                )
                author_result.rounds.append(round_result)

                # ------- 为下一轮准备：记录当前轮分数 + Host 反馈 -------
                prev_rs_scores = rs_scores.scores
                prev_cs_scores = cs_scores.scores
                prev_wr_scores = wr_scores.scores

                prev_host_fb_rs = host_fb.comments_for_research_style
                prev_host_fb_cs = host_fb.comments_for_collab
                prev_host_fb_wr = host_fb.comments_for_rhythm

            all_results.append(author_result)
        except QwenAPIError as e:
            print(f"[MAS] 作者 {author_id} - {author_name} 调用千问失败，跳过该作者：{e}")
            # 造一个“空结果”，后面导出时当作没有 MAS
            empty_result = AuthorMasResult(
                author_id=author_id,
                author_name=author_name,
                rounds=[]
            )
            all_results.append(empty_result)
            continue

    # 1) 生成 demo 专用 JSON（只包含 DEMO_AUTHOR_IDS，全量文本）
    demo_set = set(demo_set)
    demo_results = [a for a in all_results if a.author_id in demo_set]
    if demo_results:
        demo_path = output_rounds_path.replace(".json", "_demo.json")
        demo_data = [a.to_dict() for a in demo_results]
        with open(demo_path, "w", encoding="utf-8") as f:
            json.dump(demo_data, f, ensure_ascii=False, indent=2)
        print(f"[MAS] Demo 学者完整流程已写入: {demo_path}")
    else:
        print("[MAS] 没有配置 DEMO_AUTHOR_IDS 或未命中任何作者，不生成 demo 文件。")

    # 2) 对非 demo 作者裁剪文本，只保留数值信息，然后写主 JSON
    _trim_non_demo_text_fields(all_results)
    output_data = [a.to_dict() for a in all_results]
    with open(output_rounds_path, "w", encoding="utf-8") as f:
        json.dump(output_data, f, ensure_ascii=False, indent=2)

    print(f"[MAS] 全部作者评估完成，结果已写入: {output_rounds_path}")
