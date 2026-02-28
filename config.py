# mas/config.py

"""
配置千问 API、MAS 轮数等。

真实使用时需要改的地方：
- QWEN_API_BASE
- QWEN_API_KEY
- QWEN_MODEL
"""

import os

# 千问 API 基地址（示例占位，真实用的时候改成你们平台给的地址）
QWEN_API_BASE = os.getenv("QWEN_API_BASE", "https://api.siliconflow.cn/v1/chat/completions")

# 千问 API KEY（建议用环境变量 QWEN_API_KEY 配置）
QWEN_API_KEY = os.getenv("QWEN_API_KEY", "sk-cgfwaghwoojusajnnllwrpozsvkbwfjdnqxuljhxtvobomjy")

# 模型名称（根据你们平台实际型号填写，比如 "qwen-max" / "qwen-plus"）
QWEN_MODEL = os.getenv("QWEN_MODEL", "Qwen/Qwen3-VL-8B-Instruct")

# MAS 迭代轮数 σ
MAX_ROUNDS = int(os.getenv("MAS_MAX_ROUNDS", "3"))

# 论文展示用的 demo 学者 ID 列表（可选）
DEMO_AUTHOR_IDS = [351, 859]  # 可以之后换成需要的 author_id 列表
