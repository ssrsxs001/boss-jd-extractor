import json
import re
from pathlib import Path
from typing import List, Optional

from .models import JobInfo

FIELD_ALIASES = {
    "title": ["title", "jobName", "positionName", "job_name", "position", "岗位名称", "职位名称", "岗位", "职位"],
    "company": ["company", "brandName", "companyName", "company_name", "brand_name", "公司", "公司名称", "招聘企业"],
    "company_type": ["companyType", "company_type", "companyKind", "公司类型", "企业性质", "公司性质"],
    "city": ["city", "cityName", "locationName", "city_name", "工作城市", "城市", "工作地点"],
    "salary": ["salary", "salaryDesc", "salary_desc", "薪资", "薪资范围", "薪酬"],
    "experience": ["experience", "jobExperience", "experience_name", "经验", "经验要求"],
    "education": ["education", "jobDegree", "education_name", "学历", "学历要求"],
    "industry": ["industry", "industryName", "industry_name", "行业", "所属行业"],
    "tags": ["tags", "labels", "skills", "positionLabels", "标签", "技能标签"],
    "job_desc": ["job_desc", "jobDesc", "description", "职位描述", "工作内容", "岗位描述"],
    "responsibilities": ["responsibilities", "duty", "duties", "岗位职责", "职责"],
    "requirements": ["requirements", "requirement", "任职要求", "岗位要求", "要求"],
    "welfare": ["welfare", "welfareList", "福利", "福利待遇"],
    "employment_type": ["employment_type", "employmentType", "招聘性质", "用工性质", "岗位性质", "工作性质"],
    "url": ["url", "link", "jobUrl", "job_url", "链接"],
}


def _find_field(raw: dict, aliases: List[str]) -> Optional[str]:
    for key in aliases:
        if key in raw:
            value = raw[key]
            if isinstance(value, list):
                return "、".join(str(v) for v in value)
            return str(value)
    return None


def _normalize_json(job: dict) -> dict:
    normalized = {}
    for field_name, aliases in FIELD_ALIASES.items():
        if field_name == "tags":
            continue
        normalized[field_name] = _find_field(job, aliases) or ""
    normalized["intent_id"] = str(job.get("intent_id") or job.get("intentId") or "")
    normalized["source"] = "json"
    tags = job.get("tags") or job.get("labels") or job.get("positionLabels")
    if isinstance(tags, list):
        normalized["tags"] = [str(t) for t in tags]
    elif tags:
        normalized["tags"] = [t.strip() for t in str(tags).replace("、", " ").split() if t.strip()]
    else:
        normalized["tags"] = []
    return normalized


def _strip_html(text: str) -> str:
    text = re.sub(r"<br\s*/?>", "\n", text)
    text = re.sub(r"</p>", "\n", text, flags=re.IGNORECASE)
    text = re.sub(r"<[^>]+>", "", text)
    text = re.sub(r"&nbsp;", " ", text)
    text = re.sub(r"\n{2,}", "\n", text)
    return text.strip()


def _guess_fields_from_text(text: str, intent_id: str, url: str) -> JobInfo:
    info = JobInfo(intent_id=intent_id, url=url, source="text")
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    if lines:
        info.title = lines[0]
    for ln in lines[:20]:
        if "薪资" in ln and "：" in ln:
            info.salary = ln.split("：", 1)[1]
        if "城市" in ln and "：" in ln:
            info.city = ln.split("：", 1)[1]
        if "经验" in ln and "：" in ln:
            info.experience = ln.split("：", 1)[1]
        if "学历" in ln and "：" in ln:
            info.education = ln.split("：", 1)[1]
        if "公司" in ln and "：" in ln and not info.company:
            info.company = ln.split("：", 1)[1]
    info.job_desc = "\n".join(lines)
    return info


def extract_from_json_file(path: str, url_map: Optional[dict] = None) -> List[JobInfo]:
    raw = json.loads(Path(path).read_text(encoding="utf-8"))
    if isinstance(raw, dict):
        raw = raw.get("data") or raw.get("list") or raw.get("jobs") or [raw]
    jobs: List[JobInfo] = []
    for item in raw:
        normalized = _normalize_json(item)
        if url_map:
            key = normalized["title"] + "|" + normalized["company"]
            for k, v in url_map.items():
                if key == k:
                    normalized["url"] = v
        jobs.append(JobInfo.from_dict(normalized))
    return jobs


def extract_from_html_file(path: str, intent_id: str = "", url: str = "") -> List[JobInfo]:
    text = Path(path).read_text(encoding="utf-8", errors="ignore")
    text = _strip_html(text)
    info = _guess_fields_from_text(text, intent_id, url)
    return [info]


def extract_from_text_file(path: str, intent_id: str = "", url: str = "") -> List[JobInfo]:
    text = Path(path).read_text(encoding="utf-8", errors="ignore")
    text = _strip_html(text)
    info = _guess_fields_from_text(text, intent_id, url)
    return [info]


def extract_from_dict(job: dict) -> JobInfo:
    return JobInfo.from_dict(_normalize_json(job))
