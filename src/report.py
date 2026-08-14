import json
from datetime import datetime
from pathlib import Path
from typing import Dict, List

from .analyzer import analyze_job
from .models import JobInfo

OUTPUT_RAW = Path("output/raw")
OUTPUT_ANALYSIS = Path("output/analysis")


def _safe(value: str) -> str:
    return (value or "").strip()


def _tag(value: str) -> str:
    v = _safe(value)
    return v if v else "—"


def _visual_width(text: str) -> int:
    return sum(2 if ord(ch) > 0x2E7F else 1 for ch in text)


def _pad(text: str, width: int) -> str:
    result = ""
    total = 0
    for ch in text:
        cw = 2 if ord(ch) > 0x2E7F else 1
        if total + cw > width:
            break
        result += ch
        total += cw
    return result + " " * (width - total)


CARD_WIDTH = 46


def _card_line(text: str) -> str:
    return f"│ {_pad(text, CARD_WIDTH)} │"


def _card(job: JobInfo, analysis: Dict) -> str:
    title = _tag(job.title)
    salary = _tag(job.salary)
    meta = " / ".join(x for x in [_tag(job.city), _tag(job.experience), _tag(job.education)] if x != "—")
    comp = _tag(job.company)
    comp_kind = _tag(job.company_type)
    industry = _tag(job.industry)
    border = "┌" + "─" * (CARD_WIDTH + 2) + "┐"
    divider = "├" + "─" * (CARD_WIDTH + 2) + "┤"
    bottom = "└" + "─" * (CARD_WIDTH + 2) + "┘"

    lines = [
        border,
        _card_line(f" {title}"),
        _card_line(f" {salary}"),
        _card_line(f" {meta}"),
        divider,
        _card_line(f" {comp}"),
        _card_line(f" {comp_kind} · {industry}"),
        divider,
    ]
    if job.tags:
        lines.append(_card_line(f" {' '.join(_tag(t) for t in job.tags)}"))
    lines.append(bottom)
    return "\n".join(lines)


def render_raw_md(job: JobInfo, analysis: Dict, out_dir: Path = OUTPUT_RAW) -> Path:
    out_dir.mkdir(parents=True, exist_ok=True)
    name = f"{job.intent_id or 'job'}_{_safe(job.title).replace('/', '_') or 'untitled'}.md"
    path = out_dir / name
    card = _card(job, analysis)

    sections = [
        f"# {_tag(job.title)}",
        "",
        "## 手机端职位卡片",
        "",
        "```",
        card,
        "```",
        "",
        "## 岗位信息",
        "",
        "| 字段 | 内容 |",
        "| --- | --- |",
        f"| 意向编号 | {_tag(job.intent_id)} |",
        f"| 职位名称 | {_tag(job.title)} |",
        f"| 公司 | {_tag(job.company)} |",
        f"| 公司类型 | {_tag(job.company_type)} |",
        f"| 城市 | {_tag(job.city)} |",
        f"| 薪资 | {_tag(job.salary)} |",
        f"| 经验 | {_tag(job.experience)} |",
        f"| 学历 | {_tag(job.education)} |",
        f"| 行业 | {_tag(job.industry)} |",
        f"| 岗位性质 | {_tag(job.employment_type)} |",
        f"| 标签 | {_tag(' '.join(job.tags))} |",
        f"| 链接 | {_tag(job.url)} |",
        "",
        "## 职位描述",
        "",
        _safe(job.job_desc) or "（原文缺失，请补充）",
        "",
        "## 岗位职责",
        "",
        _safe(job.responsibilities) or "（原文缺失）",
        "",
        "## 任职要求",
        "",
        _safe(job.requirements) or "（原文缺失）",
        "",
        "## 福利待遇",
        "",
        _safe(job.welfare) or "（原文缺失）",
        "",
        "## 自动化分析",
        "",
        f"- 分类：{analysis['category_name']}",
        f"- 稳定性评分：{analysis['stability_score']}/100",
        f"- 公司性质判断：{analysis['company_kind']}",
        f"- 推荐意见：{analysis['recommendation']}",
        "",
    ]
    for flag in analysis["flags"]:
        sections.append(f"- 提示：{flag}")
    sections.append("")

    path.write_text("\n".join(sections), encoding="utf-8")
    return path


def render_analysis_md(jobs: List[JobInfo], analyses: List[Dict], out_dir: Path = OUTPUT_ANALYSIS) -> Path:
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / "analysis_compare.md"

    ranking = sorted(zip(jobs, analyses), key=lambda x: x[1]["stability_score"], reverse=True)

    rows = []
    for job, analysis in ranking:
        rows.append(
            f"| {_tag(job.intent_id) or '-'} | {_tag(job.title)} | {_tag(job.company)} | "
            f"{_tag(job.city)} | {_tag(job.salary)} | {analysis['stability_score']} | "
            f"{analysis['category_name']} | {analysis['company_kind']} |"
        )

    sections = [
        "# 意向对比分析报告",
        "",
        f"生成时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        "",
        "## 稳定性排序（从高到低）",
        "",
        "| 意向 | 职位 | 公司 | 城市 | 薪资 | 稳定性分 | 分类 | 公司性质 |",
        "| --- | --- | --- | --- | --- | --- | --- | --- |",
        *rows,
        "",
        "## 分类汇总",
        "",
    ]

    by_cat: Dict[str, List[int]] = {}
    for job, analysis in ranking:
        by_cat.setdefault(analysis["category_name"], []).append(job.intent_id or job.title)
    for cat, items in by_cat.items():
        sections.append(f"- **{cat}**：{', '.join(items)}")

    sections.extend(["", "## 逐条分析", ""])
    for job, analysis in ranking:
        sections.append(_card(job, analysis))
        sections.append("")
        sections.append(f"- 分类：{analysis['category_name']}")
        sections.append(f"- 稳定性评分：{analysis['stability_score']}/100")
        sections.append(f"- 公司性质：{analysis['company_kind']}")
        for flag in analysis["flags"]:
            sections.append(f"- 提示：{flag}")
        sections.append(f"- 推荐：{analysis['recommendation']}")
        sections.append("")

    sections.extend([
        "## 跳槽方向建议",
        "",
        "1. 优先投外企大厂智能制造/自动化/视觉/AOI/MES/设备类岗位，稳定性与裁员补偿最好。",
        "2. 国内头部制造（富士康/立讯/歌尔/京东方等）作为第二梯队。",
        "3. 工业 AI 边缘部署可积累技术，但优先选自有产线主体而非交付乙方。",
        "4. 纯大模型部署实施/驻场外包类岗位仅作过渡。",
        "",
    ])

    path.write_text("\n".join(sections), encoding="utf-8")
    return path


def export_json(jobs: List[JobInfo], analyses: List[Dict], path: Path = OUTPUT_RAW / "jobs.json") -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    data = [{"job": j.to_dict(), "analysis": a} for j, a in zip(jobs, analyses)]
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    return path
