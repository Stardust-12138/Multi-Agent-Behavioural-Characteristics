# mas/qwen_client.py

import requests
from typing import List, Dict, Any

from .config import QWEN_API_BASE, QWEN_API_KEY, QWEN_MODEL


class QwenAPIError(Exception):
    pass


def call_qwen(
    messages: List[Dict[str, Any]],
    temperature: float = 0.7,
    max_tokens: int = 2048,
    retries: int = 3,
    timeout: int = 300,   # 这里比原来的 60 秒更宽松
) -> str:
    """
    调用千问接口，增加了重试机制和更长的超时时间。
    - retries: 超时/网络错误时最多重试次数
    - timeout: 每次请求的 read timeout（秒）
    """

    headers = {
        "Authorization": f"Bearer {QWEN_API_KEY}",
        "Content-Type": "application/json",
    }

    payload = {
        "model": QWEN_MODEL,
        "messages": messages,
        "temperature": temperature,
        "max_tokens": max_tokens,
    }

    last_err = None

    for attempt in range(1, retries + 1):
        try:
            resp = requests.post(
                QWEN_API_BASE,
                headers=headers,
                json=payload,
                timeout=timeout,  # 这里比原来大
            )
            resp.raise_for_status()
            data = resp.json()
            break  # 请求成功，跳出重试循环

        except requests.exceptions.ReadTimeout as e:
            print(f"[QWEN] 第 {attempt}/{retries} 次请求超时: {e}")
            last_err = e

        except requests.exceptions.ConnectionError as e:
            print(f"[QWEN] 第 {attempt}/{retries} 次连接错误: {e}")
            last_err = e

        except Exception as e:
            # 其它异常直接抛出（比如返回不是 JSON）
            raise QwenAPIError(f"调用 Qwen 发生异常: {e}")

    else:
        # for 没有 break，说明重试次数用完仍然失败
        raise QwenAPIError(f"多次调用 Qwen 超时/失败: {last_err}")

    # ========= 解析返回 =========
    try:
        choices = data["choices"]
        reply_text = choices[0]["message"]["content"]
    except Exception as e:
        raise QwenAPIError(f"解析 Qwen 返回异常: {e}, 原始响应: {data}")

    return reply_text
