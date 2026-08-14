from typing import Dict, List

from .models import JobInfo

OUTSOURCE_KEYWORDS = [
    "驻场", "外派", "外包", "派遣", "项目制", "人力外包", "劳务", "第三方",
    "交付工程师", "交付实施", "实施工程师", "外派到", "驻点", "人力派遣",
    "承接", "乙方", "客户现场", "项目交付",
]

STABLE_KEYWORDS = [
    "自动化", "设备", "视觉", "aoi", "mes", "plc", "智能制造", "测试开发",
    "产线", "上位机", "scada", "边缘计算", "工业", "scada", "工控",
    "数据采集", "产线测试", "测试工程师", "iot", "dcs", "传感器", "机器人",
    "电池测试", "笔记本测试", "硬件测试", "可靠性测试",
]

UNSTABLE_SIGNAL_WORDS = ["创业", "初创", "融资", "天使轮", "a轮", "b轮", "客户数量较少"]

ENTRY_TYPE_MAP = {
    "stable": "甲方稳定岗",
    "outsource": "外包/派遣风险",
    "ai_delivery": "AI 交付乙方",
    "startup": "创业公司",
}


def _text_blob(job: JobInfo) -> str:
    parts = [job.title, job.job_desc, job.responsibilities, job.requirements, job.employment_type, job.industry]
    return " ".join(parts).lower()


def _score_outsource(job: JobInfo) -> int:
    blob = _text_blob(job)
    score = 0
    for kw in OUTSOURCE_KEYWORDS:
        if kw in blob:
            score += 1
    if "交付" in job.title or "实施" in job.title:
        score += 2
    if "科技" in job.company or "智能" in job.company or "信息" in job.company:
        if "招聘" not in job.company:
            score += 1
    return score


def _score_stability(job: JobInfo) -> int:
    blob = _text_blob(job)
    score = 0
    for kw in STABLE_KEYWORDS:
        if kw in blob:
            score += 1
    if any(t in job.title for t in ["工程师", "技术", "开发"]):
        score += 1
    if "外企" in blob or "欧美" in blob or "世界500强" in blob:
        score += 2
    return score


def _company_kind(job: JobInfo) -> str:
    blob = (job.company_type + " " + job.industry + " " + job.job_desc).lower()
    if any(k in blob for k in ["外资", "外企", "欧美", "日资", "韩资", "合资"]):
        return "外企"
    if any(k in blob for k in ["上市公司", "500强", "国企", "央企", "大型"]):
        return "大型企业"
    if any(k in blob for k in OUTSOURCE_KEYWORDS):
        return "外包/派遣"
    return "未知"


def analyze_job(job: JobInfo) -> Dict:
    outscore = _score_outsource(job)
    stascore = _score_stability(job)
    blob = _text_blob(job)
    company_kind = _company_kind(job)

    flags = []
    if outscore >= 3:
        category = "outsource"
        flags.append("外包/派遣/驻场信号明显，建议核实劳动合同主体")
    elif outscore >= 1:
        category = "ai_delivery" if ("部署" in blob or "大模型" in blob) else "outsource"
        flags.append("存在外包/交付/驻场信号，需确认合同主体与实际用工单位")
    elif stascore >= 4:
        category = "stable"
        flags.append("职责偏自有产线/设备/自动化，稳定性较好")
    elif any(w in blob for w in UNSTABLE_SIGNAL_WORDS):
        category = "startup"
        flags.append("公司处创业/早期阶段，稳定性存疑")
    else:
        category = "stable"
        flags.append("信息不足，建议补充 JD 与公司背景后复核")

    stability_score = min(100, 40 + stascore * 8 - outscore * 10)

    keyword_hits = {
        "外包信号": [kw for kw in OUTSOURCE_KEYWORDS if kw in blob],
        "稳定信号": [kw for kw in STABLE_KEYWORDS if kw in blob],
    }

    return {
        "category": category,
        "category_name": ENTRY_TYPE_MAP[category],
        "stability_score": stability_score,
        "outsource_score": outscore,
        "stability_hits": stascore,
        "company_kind": company_kind,
        "flags": flags,
        "keyword_hits": keyword_hits,
        "recommendation": _recommendation(category),
    }


def _recommendation(category: str) -> str:
    if category == "outsource":
        return "不建议优先考虑；若必须去，先确认合同主体、社保缴纳方、薪资发放方是否一致。"
    if category == "ai_delivery":
        return "属于 AI 交付/实施乙方，稳定性取决于项目持续性；适合作为过渡或积累大模型部署经验。"
    if category == "stable":
        return "符合制造业稳定路线，优先考虑；确认企业性质与外企合规裁员补偿。"
    if category == "startup":
        return "初创公司成长空间大但稳定性弱，建议评估融资背景与业务现金流。"
    return "建议补充更多信息后复核。"


def analyze_jobs(jobs: List[JobInfo]) -> List[Dict]:
    return [analyze_job(j) for j in jobs]
