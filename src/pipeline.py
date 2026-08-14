from pathlib import Path
from typing import Dict, List, Optional

from .analyzer import analyze_jobs
from .extractor import (
    extract_from_dict,
    extract_from_html_file,
    extract_from_json_file,
    extract_from_text_file,
)
from .models import JobInfo
from .report import export_json, render_analysis_md, render_raw_md


def _detect_source(path: str) -> str:
    suffix = Path(path).suffix.lower()
    return suffix


def load_jobs(data_sources: List[str], links_map: Optional[Dict[str, str]] = None) -> List[JobInfo]:
    jobs: List[JobInfo] = []
    for source in data_sources:
        suffix = _detect_source(source)
        if suffix == ".json":
            jobs.extend(extract_from_json_file(source))
        elif suffix == ".html" or suffix == ".htm":
            jobs.append(extract_from_html_file(source)[0])
        else:
            jobs.append(extract_from_text_file(source)[0])
    return jobs


def load_jobs_from_dicts(items: List[dict]) -> List[JobInfo]:
    return [extract_from_dict(item) for item in items]


def run_pipeline(
    jobs: List[JobInfo],
    raw_dir: Path = Path("output/raw"),
    analysis_dir: Path = Path("output/analysis"),
) -> dict:
    analyses = analyze_jobs(jobs)
    raw_files = [render_raw_md(job, analysis, raw_dir) for job, analysis in zip(jobs, analyses)]
    compare_file = render_analysis_md(jobs, analyses, analysis_dir)
    json_file = export_json(jobs, analyses, raw_dir / "jobs.json")
    return {
        "job_count": len(jobs),
        "raw_files": [str(p) for p in raw_files],
        "compare_file": str(compare_file),
        "json_file": str(json_file),
    }
