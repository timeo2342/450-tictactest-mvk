import json
import os
import sys
import tempfile
from pathlib import Path

from deploy import (check_release_commit, check_release_run, command, digest, canonical, get_manifest,
                    read_decision, validate_approval)
from release_assets import valid_tag


def main():
    repo = os.environ["GITHUB_REPOSITORY"]
    tag = valid_tag(os.environ["RELEASE_TAG"])
    target = os.environ["DEPLOY_TARGET"]
    mode = os.environ["DEPLOY_MODE"]
    if (target, mode) not in {("staging", "redeploy"), ("prod", "promote"), ("prod", "rollback")}:
        raise ValueError("Select staging/redeploy, prod/promote or prod/rollback")
    command("git", "fetch", "origin", "main", "--tags")
    with tempfile.TemporaryDirectory() as directory:
        work = Path(directory)
        manifest, sha = get_manifest(repo, tag, work / "release")
        check_release_commit(tag, manifest["commit"])
        check_release_run(repo, tag, manifest["commit"])
        if target == "staging":
            return
        environment = json.loads(command("gh", "api", f"repos/{repo}/environments/prod"))
        if not any(rule["type"] == "required_reviewers" and rule.get("reviewers")
                   for rule in environment.get("protection_rules", [])):
            raise ValueError("Configure Required Reviewers on the Prod GitHub Environment")
        decision = read_decision(tag)
        if decision["manifest_sha256"] != sha:
            raise ValueError("Acceptance record is for a different release manifest")
        if mode == "rollback":
            print("Prior Prod approval found. The Prod job checks the deployed history before rollback.")
            return
        validate_approval(decision)
        run_id = str(decision["staging_run_id"])
        if not run_id.isascii() or not run_id.isdecimal():
            raise ValueError("Expected the numeric staging workflow run ID")
        run = json.loads(command("gh", "run", "view", run_id, "--repo", repo, "--json", "workflowName,conclusion,url"))
        if run["conclusion"] != "success" or run["workflowName"] not in ("Application Release", "Application Deployment"):
            raise ValueError("The specified Staging workflow did not pass")
        command("gh", "run", "download", run_id, "--repo", repo, "--name", "staging-deployment",
                "--dir", str(work / "verification"))
        receipt = json.loads((work / "verification" / "receipt.json").read_bytes())
        if (receipt["environment"] != "staging" or receipt["tag"] != tag or receipt["run_url"] != run["url"]
                or receipt["manifest_sha256"] != sha
                or digest(canonical(receipt)) != decision["staging_receipt_sha256"]):
            raise ValueError("Staging evidence does not match the approved release")
        print(f"Staging gates passed: {run['url']}")
        summary = os.environ.get("GITHUB_STEP_SUMMARY")
        if summary:
            with Path(summary).open("a", encoding="utf-8") as out:
                out.write(f"### Prod approval for {tag}\n\n"
                          f"- [Staging run and reports]({run['url']})\n"
                          f"- [Acceptance protocol]({os.environ['GITHUB_SERVER_URL']}/{repo}"
                          f"/blob/main/docs/abnahme/{tag}.md)\n")


if __name__ == "__main__":
    try:
        main()
    except (KeyError, OSError, ValueError) as error:
        sys.exit(str(error))
