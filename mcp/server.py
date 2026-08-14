import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.models import JobInfo
from src.analyzer import analyze_job, analyze_jobs
from src.pipeline import load_jobs, run_pipeline
from src.publisher import build_remote_url, commit_and_push, get_token

TOOLS = [
    {
        "name": "extract_jobs",
        "description": "从 JSON/HTML/文本数据源文件提取 BOSS 职位详情",
        "inputSchema": {
            "type": "object",
            "properties": {
                "sources": {"type": "array", "items": {"type": "string"}, "description": "数据源文件路径列表"},
            },
            "required": ["sources"],
        },
    },
    {
        "name": "analyze_jobs",
        "description": "对职位 JSON 数据做稳定性/外包风险分析",
        "inputSchema": {
            "type": "object",
            "properties": {
                "jobs": {"type": "array", "items": {"type": "object"}, "description": "职位对象列表"},
            },
            "required": ["jobs"],
        },
    },
    {
        "name": "run_pipeline",
        "description": "一键执行：提取 -> 分析 -> 生成手机 UI 风格 raw/对比 md 报告",
        "inputSchema": {
            "type": "object",
            "properties": {
                "sources": {"type": "array", "items": {"type": "string"}, "description": "数据源文件路径列表"},
            },
            "required": ["sources"],
        },
    },
]


def _extract_jobs(params: dict) -> dict:
    jobs = load_jobs(params["sources"])
    return {"jobs": [j.to_dict() for j in jobs]}


def _analyze_jobs(params: dict) -> dict:
    jobs = [JobInfo.from_dict(item) for item in params["jobs"]]
    analyses = analyze_jobs(jobs)
    return {"analyses": analyses}


def _run_pipeline(params: dict) -> dict:
    jobs = load_jobs(params["sources"])
    result = run_pipeline(jobs)
    result["jobs"] = [j.to_dict() for j in jobs]
    return result


HANDLERS = {
    "extract_jobs": _extract_jobs,
    "analyze_jobs": _analyze_jobs,
    "run_pipeline": _run_pipeline,
}


def _handle(method: str, params: dict) -> dict:
    if method in HANDLERS:
        result = HANDLERS[method](params)
        return {"result": result}
    return {"error": {"code": -32601, "message": f"unknown tool: {method}"}}


def main() -> None:
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            msg = json.loads(line)
        except json.JSONDecodeError:
            continue
        msg_id = msg.get("id")
        method = msg.get("method")

        if method == "initialize":
            response = {
                "jsonrpc": "2.0",
                "id": msg_id,
                "result": {
                    "protocolVersion": "2024-11-05",
                    "capabilities": {"tools": {}},
                    "serverInfo": {"name": "boss-jd-extractor", "version": "0.1.0"},
                },
            }
        elif method == "tools/list":
            response = {"jsonrpc": "2.0", "id": msg_id, "result": {"tools": TOOLS}}
        elif method == "tools/call":
            name = msg.get("params", {}).get("name")
            params = msg.get("params", {}).get("arguments", {}) or {}
            if name not in HANDLERS:
                response = {
                    "jsonrpc": "2.0",
                    "id": msg_id,
                    "result": {"content": [{"type": "text", "text": f"unknown tool: {name}"}], "isError": True},
                }
            else:
                try:
                    payload = _handle(name, params)
                    text = json.dumps(payload["result"], ensure_ascii=False, indent=2)
                    response = {"jsonrpc": "2.0", "id": msg_id, "result": {"content": [{"type": "text", "text": text}]}}
                except Exception as exc:  # noqa: BLE001
                    response = {
                        "jsonrpc": "2.0",
                        "id": msg_id,
                        "result": {"content": [{"type": "text", "text": str(exc)}], "isError": True},
                    }
        else:
            response = {"jsonrpc": "2.0", "id": msg_id, "result": {}}

        sys.stdout.write(json.dumps(response, ensure_ascii=False) + "\n")
        sys.stdout.flush()


if __name__ == "__main__":
    main()
