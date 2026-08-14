import os
import subprocess
from pathlib import Path
from typing import List, Optional


def run_git(args: List[str], cwd: Path) -> str:
    result = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)} failed: {result.stderr.strip()}")
    return result.stdout.strip()


def get_token() -> str:
    token = os.environ.get("BOSS_JD_GIT_TOKEN", "")
    if not token:
        raise RuntimeError("未设置 BOSS_JD_GIT_TOKEN 环境变量")
    return token


def build_remote_url(platform: str, token: str, owner: str, repo: str) -> str:
    host = "github.com" if platform == "github" else "gitee.com"
    if platform == "gitee":
        return f"https://{owner}:{token}@{host}/{owner}/{repo}.git"
    return f"https://x-access-token:{token}@{host}/{owner}/{repo}.git"


def configure_local(cwd: Path, user_name: Optional[str] = None, user_email: Optional[str] = None) -> None:
    if user_name:
        run_git(["config", "user.name", user_name], cwd)
    if user_email:
        run_git(["config", "user.email", user_email], cwd)


def commit_and_push(
    repo_dir: Path,
    remote_url: str,
    branch: str = "main",
    commit_msg: Optional[str] = None,
    files: Optional[List[str]] = None,
) -> str:
    repo_dir.mkdir(parents=True, exist_ok=True)
    if not (repo_dir / ".git").exists():
        run_git(["init", "-b", branch], repo_dir)

    for f in files or []:
        run_git(["add", f], repo_dir)
    if not run_git(["status", "--porcelain"], repo_dir):
        return "无改动，跳过提交"

    remotes = run_git(["remote"], repo_dir)
    if remotes:
        run_git(["remote", "remove", "origin"], repo_dir)
    run_git(["remote", "add", "origin", remote_url], repo_dir)
    msg = commit_msg or "docs: 更新 BOSS 职位提取与分析报告"
    run_git(["commit", "-m", msg], repo_dir)
    run_git(["branch", "-M", branch], repo_dir)
    run_git(["push", "-u", "origin", branch], repo_dir)
    return f"已推送到 {branch} 分支"
