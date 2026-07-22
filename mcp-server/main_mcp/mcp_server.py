from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any
from urllib import error as urllib_error
from urllib import request as urllib_request

from mcp.server.fastmcp import FastMCP


mcp = FastMCP(name="mcp-server")


def _topics_file_path() -> Path:
    return Path(__file__).resolve().parent.parent / "data" / "topics.json"


def _load_topics_data() -> dict[str, Any]:
    with _topics_file_path().open("r", encoding="utf-8") as file_handle:
        return json.load(file_handle)


def _find_topic_context(topics_data: dict[str, Any], topic_id: int | None, topic_query: str | None) -> str:
    data = topics_data.get("data", [])

    selected_item = None
    if topic_id is not None:
        selected_item = next((item for item in data if item.get("id") == topic_id), None)
    elif topic_query:
        lowered_query = topic_query.lower()
        selected_item = next(
            (
                item
                for item in data
                if lowered_query in str(item.get("topic", "")).lower()
                or lowered_query in str(item.get("question", "")).lower()
            ),
            None,
        )

    if not selected_item:
        return ""

    parts = [
        f"Topic ID: {selected_item.get('id')}",
        f"Topic: {selected_item.get('topic')}",
        f"Question: {selected_item.get('question')}",
        f"Source URL: {selected_item.get('source_url')}",
    ]

    chart_type = selected_item.get("chart_type")
    if chart_type:
        parts.insert(2, f"Chart type: {chart_type}")

    return "\n".join(parts)


def _resolve_chat_url(base_url: str) -> str:
    base_url = base_url.strip().rstrip("/")
    if base_url.endswith("/chat/completions"):
        return base_url
    if base_url.endswith("/v1"):
        return f"{base_url}/chat/completions"
    return f"{base_url}/v1/chat/completions"


def _call_llama_cpp_chat_api(
    *,
    messages: list[dict[str, str]],
    model: str,
    temperature: float,
    max_tokens: int,
) -> dict[str, Any]:
    api_url = os.getenv("LLAMA_CPP_API_URL", "http://localhost:8080/v1")
    api_key = os.getenv("LLAMA_CPP_API_KEY", "").strip()
    timeout_seconds = float(os.getenv("LLM_TIMEOUT_SECONDS", "120"))

    payload = {
        "model": model,
        "messages": messages,
        "temperature": temperature,
        "max_tokens": max_tokens,
    }

    headers = {"Content-Type": "application/json"}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"

    request_object = urllib_request.Request(
        _resolve_chat_url(api_url),
        data=json.dumps(payload).encode("utf-8"),
        headers=headers,
        method="POST",
    )

    try:
        with urllib_request.urlopen(request_object, timeout=timeout_seconds) as response:
            return json.loads(response.read().decode("utf-8"))
    except urllib_error.HTTPError as exc:
        error_body = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"llama.cpp API returned HTTP {exc.code}: {error_body}") from exc
    except urllib_error.URLError as exc:
        raise RuntimeError(f"Không thể kết nối tới llama.cpp API: {exc.reason}") from exc


@mcp.tool()
def get_topics() -> dict[str, Any]:
    """
    Lấy danh sách các chủ đề từ file topics.json.
    """

    try:
        return _load_topics_data()
    except FileNotFoundError:
        return {"error": f"Không tìm thấy file {_topics_file_path()}."}
    except json.JSONDecodeError as exc:
        return {"error": f"File topics.json không hợp lệ: {exc}"}


@mcp.tool()
def ask_llm(
    prompt: str,
    system_prompt: str = "You are an IELTS writing coach that gives clear, concise, and practical feedback.",
    topic_id: int | None = None,
    topic_query: str | None = None,
    model: str | None = None,
    temperature: float = 0.7,
    max_tokens: int = 800,
) -> dict[str, Any]:
    """
    Gọi llama.cpp theo chuẩn OpenAI-compatible và có thể thêm ngữ cảnh từ topics.json.

    Biến môi trường:
    - LLAMA_CPP_API_URL: endpoint base của llama.cpp, ví dụ http://localhost:8080/v1
    - LLAMA_CPP_API_KEY: nếu bạn bật xác thực phía ngoài
    - LLM_MODEL: tên model mặc định nếu không truyền tham số model
    - LLM_TIMEOUT_SECONDS: timeout cho request
    """

    resolved_model = model or os.getenv("LLM_MODEL", "local-model")
    messages: list[dict[str, str]] = [{"role": "system", "content": system_prompt}]

    try:
        topics_data = _load_topics_data()
        topic_context = _find_topic_context(topics_data, topic_id, topic_query)
        if topic_context:
            messages.append({"role": "system", "content": "Ngữ cảnh từ kho đề IELTS trong dự án:\n" + topic_context})
    except FileNotFoundError:
        pass
    except json.JSONDecodeError as exc:
        return {"error": f"File topics.json không hợp lệ: {exc}"}

    messages.append({"role": "user", "content": prompt})

    try:
        response_data = _call_llama_cpp_chat_api(
            messages=messages,
            model=resolved_model,
            temperature=temperature,
            max_tokens=max_tokens,
        )

        choices = response_data.get("choices", [])
        if not choices:
            return {"error": "llama.cpp trả về phản hồi không có choices.", "raw_response": response_data}

        message = choices[0].get("message", {})
        return {
            "model": resolved_model,
            "content": message.get("content", ""),
            "raw_response": response_data,
        }
    except Exception as exc:
        return {"error": str(exc)}


if __name__ == "__main__":
    mcp.run(transport="stdio")