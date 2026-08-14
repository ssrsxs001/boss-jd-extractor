import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from src.models import JobInfo
from src.pipeline import load_jobs, run_pipeline
from src.publisher import build_remote_url, commit_and_push, configure_local, get_token


def cmd_extract(args) -> None:
    jobs = load_jobs(args.source)
    for job in jobs:
        print(f"[{job.intent_id}] {job.title} | {job.company} | {job.city} | {job.salary}")


def cmd_analyze(args) -> None:
    jobs = load_jobs(args.source)
    result = run_pipeline(jobs)
    print(json.dumps(result, ensure_ascii=False, indent=2))


def cmd_publish(args) -> None:
    if not args.repo:
        raise SystemExit("缺少 --repo（owner/repo）参数")
    token = get_token()
    remote = build_remote_url(args.platform, token, args.owner or args.repo.split("/")[0], args.repo.split("/")[1])
    repo_dir = Path(args.dir or ".")
    configure_local(repo_dir, user_name=args.user_name, user_email=args.user_email)
    message = commit_and_push(repo_dir, remote, branch=args.branch, commit_msg=args.message)
    print(message)


def main() -> None:
    parser = argparse.ArgumentParser(description="BOSS 职位提取分析工具")
    sub = parser.add_subparsers(dest="command")

    p_extract = sub.add_parser("extract", help="提取职位详情")
    p_extract.add_argument("--source", nargs="+", required=True, help="数据源文件(json/html/text)")
    p_extract.set_defaults(func=cmd_extract)

    p_analyze = sub.add_parser("analyze", help="提取+分析并生成 md 报告")
    p_analyze.add_argument("--source", nargs="+", required=True, help="数据源文件")
    p_analyze.set_defaults(func=cmd_analyze)

    p_pub = sub.add_parser("publish", help="提交并推送报告到远端仓库")
    p_pub.add_argument("--platform", choices=["github", "gitee"], required=True)
    p_pub.add_argument("--repo", required=True, help="owner/repo")
    p_pub.add_argument("--owner", default="", help="GitHub/Gitee 用户名（默认取 repo 的 owner）")
    p_pub.add_argument("--branch", default="main")
    p_pub.add_argument("--message", default="docs: 更新 BOSS 职位提取与分析报告")
    p_pub.add_argument("--user-name", default="")
    p_pub.add_argument("--user-email", default="")
    p_pub.add_argument("--dir", default=".")
    p_pub.set_defaults(func=cmd_publish)

    args = parser.parse_args()
    if not args.command:
        parser.print_help()
        return
    args.func(args)


if __name__ == "__main__":
    main()
