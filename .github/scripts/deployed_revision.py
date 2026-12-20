"""Resolve the last verified main deployment that belongs to a PR's base history."""

import argparse
import json
import os
from pathlib import Path
from urllib.request import Request, urlopen


def deployed_commit(read, repository, base_commit):
    """Use GitHub deployment-job evidence, independently of the Space marker."""
    page = 1
    while True:
        runs = read(
            "actions/workflows/deploy-huggingface.yml/runs"
            f"?branch=main&status=success&per_page=100&page={page}"
        )["workflow_runs"]
        for run in runs:
            if (run.get("conclusion") != "success" or run.get("head_branch") != "main"
                    or run.get("event") not in {"push", "workflow_dispatch"}
                    or run.get("head_repository", {}).get("full_name", "").lower() != repository.lower()):
                continue
            commit = run["head_sha"]
            if commit != base_commit:
                comparison = read(f"compare/{commit}...{base_commit}")
                if (comparison.get("status") not in {"ahead", "identical"}
                        or comparison.get("merge_base_commit", {}).get("sha") != commit):
                    continue
            job_page = 1
            while True:
                jobs = read(f"actions/runs/{run['id']}/jobs?per_page=100&page={job_page}")["jobs"]
                if any(job.get("name") == "Deploy main to Hugging Face"
                       and job.get("conclusion") == "success" for job in jobs):
                    print(f"Last verified main deployment: {commit} ({run['html_url']})", flush=True)
                    return commit
                if len(jobs) < 100:
                    break
                job_page += 1
        if len(runs) < 100:
            raise RuntimeError("No successful main deployment belongs to the PR base history.")
        page += 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--github-repository", required=True)
    parser.add_argument("--base-commit", required=True)
    args = parser.parse_args()
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "CheckML-deployment-verification"}
    if os.environ.get("GH_TOKEN"):
        headers["Authorization"] = "Bearer " + os.environ["GH_TOKEN"]

    def read(path):
        request = Request(f"https://api.github.com/repos/{args.github_repository}/{path}", headers=headers)
        with urlopen(request, timeout=30) as response:
            return json.load(response)

    commit = deployed_commit(read, args.github_repository, args.base_commit)
    with Path(os.environ["GITHUB_OUTPUT"]).open("a", encoding="utf-8") as output:
        output.write(f"commit={commit}\n")


if __name__ == "__main__":
    main()
