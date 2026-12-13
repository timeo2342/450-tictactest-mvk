import argparse
import json
import mimetypes
import os
import re
import shlex
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.error import URLError
from urllib.parse import urljoin, urlsplit
from urllib.request import urlopen
from zipfile import ZipFile

from release_assets import COMMIT, FRONTEND_FILES, SHA, canonical, check_component, digest, valid_tag

COMPONENTS = ("backend", "frontend")
CONFIG_KEYS = ("TARGET_ENVIRONMENT", "AWS_ACCOUNT_ID", "AWS_REGION", "INSTANCE_ID",
               "SITE_BUCKET", "DELIVERY_BUCKET", "FRONTEND_URL", "CONSOLE_URL", "CONFIG_REVISION")
CURRENT = "state/accepted.json"
PENDING = "state/in-progress.json"


def command(*args, **kwargs):
    result = subprocess.run(args, check=True, stdout=subprocess.PIPE, timeout=60, **kwargs)
    return result.stdout


def aws(*args):
    return command("aws", "--no-cli-pager", *args)


def aws_json(*args):
    return json.loads(aws(*args, "--output", "json"))


def config_hash(config):
    if not SHA.fullmatch(config["CONFIG_REVISION"]):
        raise ValueError("Update the environment variables from the OpenTofu outputs")
    return digest(canonical({name: config[name] for name in CONFIG_KEYS}))


def now():
    return datetime.now(timezone.utc)


def stored_key(tag):
    return f"history/{valid_tag(tag)}.json"


def read_json(bucket, key):
    result = aws_json("s3api", "list-objects-v2", "--bucket", bucket, "--prefix", key, "--max-keys", "1")
    if not any(item["Key"] == key for item in result.get("Contents", [])):
        return None
    return json.loads(aws("s3", "cp", f"s3://{bucket}/{key}", "-", "--only-show-errors"))


def put(bucket, key, data, content_type, cache_control=None):
    # A real temporary file provides a known content length and works with AWS CLI on all runners.
    with tempfile.TemporaryDirectory() as directory:
        body = Path(directory) / "object"
        body.write_bytes(data)
        args = ["s3api", "put-object", "--bucket", bucket, "--key", key,
                "--body", str(body), "--content-type", content_type]
        if cache_control:
            args.extend(["--cache-control", cache_control])
        aws(*args)


def put_json(bucket, key, value):
    put(bucket, key, canonical(value) + b"\n", "application/json", "no-store")


def get_bytes(url):
    with urlopen(url, timeout=5) as response:
        if response.geturl() != url:
            raise ValueError(f"Unexpected redirect for {url}")
        body = response.read(2_000_001)
        if len(body) > 2_000_000:
            raise ValueError(f"Unexpected response size for {url}")
        return body


def version_body(component):
    return {"version": component["tag"][1:], "sha256": component["sha256"]}


def ready(config, components):
    frontend = config["FRONTEND_URL"]
    console = config["CONSOLE_URL"]
    version_url = urljoin(frontend, "version.json")
    frontend_version = version_body(components["frontend"])
    if json.loads(get_bytes(version_url)) != frontend_version:
        raise ValueError("Frontend version differs from the selected artifact")
    page = urljoin(frontend, f"site/{frontend_version['sha256']}/index.html")
    if b'id="console"' not in get_bytes(page) or b"./version.json" not in get_bytes(frontend):
        raise ValueError("The frontend launcher or game page is missing")
    if json.loads(get_bytes(urljoin(console, "version.json"))) != version_body(components["backend"]):
        raise ValueError("Backend version differs from the selected artifact")
    if b"ttyd" not in get_bytes(console).lower():
        raise ValueError("The Web console is not serving ttyd")


def validate_target(target, config):
    if config["TARGET_ENVIRONMENT"] != target or config["SITE_BUCKET"] == config["DELIVERY_BUCKET"]:
        raise ValueError("Deployment variables refer to a different environment")
    for key in ("FRONTEND_URL", "CONSOLE_URL"):
        url = urlsplit(config[key])
        if (url.scheme not in ("http", "https") or not url.hostname or url.username or url.query
                or url.fragment or (target == "prod" and url.scheme != "https")):
            raise ValueError(f"Invalid deployment URL in {key}")
    if aws_json("sts", "get-caller-identity")["Account"] != config["AWS_ACCOUNT_ID"]:
        raise ValueError("AWS credentials point to a different account")
    instances = aws_json("ec2", "describe-instances", "--instance-ids", config["INSTANCE_ID"])
    instance, = [item for entry in instances["Reservations"] for item in entry["Instances"]]
    tags = {item["Key"]: item["Value"] for item in instance.get("Tags", [])}
    if tags.get("Environment") != target or instance["State"]["Name"] != "running":
        raise ValueError("The EC2 instance is stopped or does not belong to this environment")
    for bucket in (config["SITE_BUCKET"], config["DELIVERY_BUCKET"]):
        tags = aws_json("s3api", "get-bucket-tagging", "--bucket", bucket)["TagSet"]
        if {"Key": "Environment", "Value": target} not in tags:
            raise ValueError("An S3 bucket belongs to a different environment")


def use_assets(repo, tag, filenames, directory):
    directory.mkdir(parents=True, exist_ok=True)
    args = ["gh", "release", "download", valid_tag(tag), "--repo", repo, "--dir", str(directory)]
    for file in filenames:
        args.extend(["--pattern", file])
    command(*args)


def get_manifest(repo, tag, folder):
    use_assets(repo, tag, ["release-manifest.json"], folder)
    payload = (folder / "release-manifest.json").read_bytes()
    manifest = json.loads(payload)
    if manifest["schema"] != 1 or manifest["tag"] != tag or not COMMIT.fullmatch(manifest["commit"]):
        raise ValueError("Invalid release manifest")
    for component in COMPONENTS:
        data = check_component(component, manifest["components"][component])
        if data["tag"] != tag:
            raise ValueError("Published manifests must describe the assets of their own tag")
    return manifest, digest(payload)


def check_release_commit(tag, commit):
    valid_tag(tag)
    fetched_tag = f"refs/tictactest/releases/{tag}"
    command("git", "fetch", "--no-tags", "origin",
            "refs/heads/main:refs/remotes/origin/main", f"refs/tags/{tag}:{fetched_tag}")
    resolved = command("git", "rev-parse", f"{fetched_tag}^{{commit}}").decode().strip()
    if resolved != commit:
        raise ValueError("Release manifest commit does not match Git tag")
    command("git", "merge-base", "--is-ancestor", commit, "origin/main")


def check_release_run(repo, tag, commit):
    runs = json.loads(command("gh", "api", f"repos/{repo}/actions/workflows/release.yml/runs"
                              f"?event=push&head_sha={commit}&per_page=30"))["workflow_runs"]
    for run in runs:
        if run["head_branch"] not in (tag, f"refs/tags/{tag}"):
            continue
        jobs = json.loads(command("gh", "api", f"repos/{repo}/actions/runs/{run['id']}/jobs?per_page=30"))["jobs"]
        if any(job["name"] == "release" and job["conclusion"] == "success" for job in jobs):
            return
    raise ValueError("No successful build-and-verify release job was found for this tag")


def select_staging(manifest, history, current):
    if history:
        return history["components"]
    result = {}
    for name in COMPONENTS:
        desired = manifest["components"][name]
        previous = (current or {}).get("components", {}).get(name)
        result[name] = previous if previous and previous["inputs"] == desired["inputs"] else desired
    return result


def components_to_upload(selected, current, repair):
    return [name for name in COMPONENTS if repair or not current
            or selected[name]["sha256"] != current["components"][name]["sha256"]]


def read_decision(tag):
    path = f"docs/abnahme/{tag}.json"
    commits = command("git", "rev-list", "--full-history", "origin/main", "--", path).decode().splitlines()
    for commit in commits:
        result = subprocess.run(("git", "show", f"{commit}:{path}"), capture_output=True, timeout=15)
        if result.returncode == 0 and json.loads(result.stdout).get("decision") == "rejected":
            raise ValueError("This release was rejected. Use a new tag for the correction.")
    decision = json.loads(command("git", "show", f"origin/main:{path}"))
    if decision["decision"] != "approved" or decision["tag"] != tag:
        raise ValueError("No approved acceptance record on protected main")
    command("git", "cat-file", "-e", f"origin/main:docs/abnahme/{tag}.md")
    return decision


def validate_approval(decision):
    approved_at = datetime.fromisoformat(decision["approved_at"].replace("Z", "+00:00"))
    if approved_at.tzinfo is None or not timedelta(0) <= now() - approved_at <= timedelta(hours=24):
        raise ValueError("Acceptance approval expired or has an invalid timestamp")
    if set(decision["passed"]) != {f"V{index}" for index in range(1, 7)}:
        raise ValueError("V1–V6 are required")
    people = [decision[name].strip().casefold() for name in ("author", "reviewer", "product_owner")]
    if any(not person for person in people) or people[0] == people[1]:
        raise ValueError("Independent review and PO acceptance must be recorded")


def check_rollback_target(decision, config, current):
    rollback = decision["rollback_target"]
    if rollback == "maintenance" and (not current or current["config_sha256"] != config_hash(config)):
        return
    known = read_json(config["DELIVERY_BUCKET"], stored_key(rollback))
    if (not known or known["environment"] != "prod"
            or known["config_sha256"] != config_hash(config)):
        raise ValueError("The declared rollback target is not a verified compatible Prod release")
    prior_decision = read_decision(rollback)
    if prior_decision["manifest_sha256"] != known["manifest_sha256"]:
        raise ValueError("The declared rollback target no longer matches its approval")


def protect_prod(tag, mode, manifest_sha, config, history, current):
    decision = read_decision(tag)
    if decision["manifest_sha256"] != manifest_sha:
        raise ValueError("Acceptance record is for a different release manifest")
    if mode == "rollback":
        if not history or history["config_sha256"] != config_hash(config):
            raise ValueError("Only a previously deployed compatible Prod release can be rolled back")
        if decision["staging_receipt_sha256"] != history["staging_receipt_sha256"]:
            raise ValueError("The approval differs from the previously deployed evidence")
        return history["components"], history["staging_receipt_sha256"]
    validate_approval(decision)
    if config_hash(config) != decision["prod_config_sha256"]:
        raise ValueError("Prod configuration changed since approval")
    check_rollback_target(decision, config, current)
    staging_bucket = os.environ["STAGING_DELIVERY_BUCKET"]
    if staging_bucket == config["DELIVERY_BUCKET"]:
        raise ValueError("Staging and Prod must have different delivery buckets")
    tags = aws_json("s3api", "get-bucket-tagging", "--bucket", staging_bucket)["TagSet"]
    if {"Key": "Environment", "Value": "staging"} not in tags:
        raise ValueError("Staging evidence bucket has the wrong environment tag")
    stage = read_json(staging_bucket, CURRENT)
    if (read_json(staging_bucket, PENDING) or not stage or stage["environment"] != "staging"
            or stage["tag"] != tag or stage["manifest_sha256"] != manifest_sha
            or digest(canonical(stage)) != decision["staging_receipt_sha256"]):
        raise ValueError("Staging no longer runs the accepted and verified candidate")
    return stage["components"], decision["staging_receipt_sha256"]


def downloaded_component(repo, selected, directory):
    directory.mkdir(parents=True, exist_ok=True)
    file = directory / selected["file"]
    if not file.exists():
        use_assets(repo, selected["tag"], [selected["file"]], directory)
    data = file.read_bytes()
    if digest(data) != selected["sha256"]:
        raise ValueError(f"Artifact SHA-256 failed: {selected['file']}")
    return data


def deploy_backend(config, selected, blob, target):
    bucket = config["DELIVERY_BUCKET"]
    sha = selected["sha256"]
    put(bucket, f"artifacts/{sha}.jar", blob, "application/java-archive")
    install = Path("scripts/cloud/install_backend.sh").read_text(encoding="utf-8")
    args = shlex.join((bucket, sha, selected["tag"][1:], config["AWS_REGION"], target))
    invocation = {"commands": [f"/bin/bash -s -- {args} <<'TICTACTEST_INSTALL_EOF'\n{install}\nTICTACTEST_INSTALL_EOF"],
                  "executionTimeout": ["90"]}
    response = aws_json("ssm", "send-command", "--document-name", "AWS-RunShellScript",
                        "--instance-ids", config["INSTANCE_ID"], "--timeout-seconds", "60",
                        "--parameters", json.dumps(invocation), "--comment", f"TicTacTest {target} {selected['tag']}")
    command_id = response["Command"]["CommandId"]
    for _ in range(45):
        result = subprocess.run(("aws", "ssm", "get-command-invocation", "--command-id", command_id,
                                 "--instance-id", config["INSTANCE_ID"], "--output", "json"),
                                capture_output=True, timeout=12)
        if result.returncode == 0:
            outcome = json.loads(result.stdout)
            if outcome["Status"] == "Success":
                return
            if outcome["Status"] not in ("Pending", "InProgress", "Delayed"):
                raise ValueError(f"SSM command {command_id}: {outcome['Status']} ({outcome['StatusDetails']})")
        elif b"InvocationDoesNotExist" not in result.stderr:
            raise ValueError(f"SSM status could not be read: {command_id}")
        time.sleep(3)
    raise ValueError(f"SSM command {command_id} timed out; check it before retrying")


def deploy_frontend(config, selected, archive_path):
    bucket = config["SITE_BUCKET"]
    prefix = f"site/{selected['sha256']}"
    if archive_path is not None:
        with ZipFile(archive_path) as archive:
            if sorted(archive.namelist()) != sorted(FRONTEND_FILES):
                raise ValueError("Unexpected entries in the frontend ZIP")
            for name in FRONTEND_FILES:
                media_type = mimetypes.guess_type(name)[0] or "application/octet-stream"
                put(bucket, f"{prefix}/{name}", archive.read(name), media_type)
    put_json(bucket, f"{prefix}/version.json", version_body(selected))
    put_json(bucket, "version.json", version_body(selected))


def apply(args, config, plan_path):
    repo = os.environ["GITHUB_REPOSITORY"]
    bucket = config["DELIVERY_BUCKET"]
    config_hash(config)
    validate_target(args.target, config)
    with tempfile.TemporaryDirectory() as directory:
        folder = Path(directory)
        manifest, manifest_sha = get_manifest(repo, args.tag, folder / "candidate")
        check_release_commit(args.tag, manifest["commit"])
        if args.mode != "release":
            check_release_run(repo, args.tag, manifest["commit"])
        current = read_json(bucket, CURRENT)
        pending = read_json(bucket, PENDING)
        prior = read_json(bucket, stored_key(args.tag))
        if prior and (prior["manifest_sha256"] != manifest_sha or prior["environment"] != args.target):
            raise ValueError("Release or environment differs from its existing receipt")
        stage_sha = None
        if args.target == "prod":
            selected, stage_sha = protect_prod(args.tag, args.mode, manifest_sha, config, prior, current)
        else:
            selected = select_staging(manifest, prior, current)
        for name in COMPONENTS:
            data = check_component(name, selected[name])
            if data["inputs"] != manifest["components"][name]["inputs"]:
                raise ValueError(f"The selected {name} is incompatible with this release")
        repair = bool(pending)
        if current and not repair:
            try:
                ready(config, current["components"])
            except (ValueError, OSError):
                repair = True
        changed = components_to_upload(selected, current, repair)
        refresh_frontend_version = (current is not None and "frontend" not in changed
                                    and selected["frontend"]["tag"] != current["components"]["frontend"]["tag"])
        downloaded = {}
        for name in changed:
            downloaded[name] = downloaded_component(repo, selected[name], folder / name)
        receipt = {
            "tag": args.tag, "environment": args.target, "manifest_sha256": manifest_sha,
            "components": selected, "config_sha256": config_hash(config),
            "staging_receipt_sha256": stage_sha, "run_url": os.environ["GITHUB_SERVER_URL"]
            + f"/{repo}/actions/runs/{os.environ['GITHUB_RUN_ID']}",
            "previous_tag": (current or {}).get("tag"), "changed": changed, "mode": args.mode,
            "previous_components": (current or {}).get("components"),
            "frontend_version_refreshed": refresh_frontend_version,
            "attempt_id": f"{os.environ['GITHUB_RUN_ID']}-{os.environ['GITHUB_RUN_ATTEMPT']}",
        }
        plan_path.parent.mkdir(parents=True, exist_ok=True)
        plan_path.write_bytes(canonical(receipt) + b"\n")
        put_json(bucket, PENDING, receipt)
        if "backend" in changed:
            deploy_backend(config, selected["backend"], downloaded["backend"], args.target)
        if "frontend" in changed:
            deploy_frontend(config, selected["frontend"], folder / "frontend" / selected["frontend"]["file"])
        elif refresh_frontend_version:
            deploy_frontend(config, selected["frontend"], None)
        print(f"{args.target}: {(current or {}).get('tag')} -> {args.tag}; uploaded {', '.join(changed) or 'no components'}")


def follow_up(args, config, plan_path):
    receipt = json.loads(plan_path.read_bytes())
    bucket = config["DELIVERY_BUCKET"]
    if receipt != read_json(bucket, PENDING) or receipt["config_sha256"] != config_hash(config):
        raise ValueError("The deployment attempt or target changed before verification")
    if args.phase == "smoke":
        deadline = time.monotonic() + 120
        while True:
            try:
                ready(config, receipt["components"])
                break
            except (ValueError, URLError, OSError) as exc:
                if time.monotonic() >= deadline:
                    raise ValueError(f"Smoke checks failed: {exc}") from exc
                time.sleep(4)
        print(f"Smoke passed for {receipt['tag']} on {receipt['environment']}")
    else:
        ready(config, receipt["components"])
        receipt["verified_at"] = now().isoformat()
        put_json(bucket, stored_key(receipt["tag"]), receipt)
        put_json(bucket, CURRENT, receipt)
        aws("s3api", "delete-object", "--bucket", bucket, "--key", PENDING)
        plan_path.with_name("receipt.json").write_bytes(canonical(receipt) + b"\n")
        print(f"Verified deployment receipt SHA-256: {digest(canonical(receipt))}")


def main():
    parser = argparse.ArgumentParser(description="Deploy or verify an existing TicTacTest release.")
    parser.add_argument("phase", choices=("apply", "smoke", "record", "config-hash"))
    parser.add_argument("--target", choices=("staging", "prod"), required=True)
    parser.add_argument("--tag", type=valid_tag)
    parser.add_argument("--mode", choices=("release", "redeploy", "promote", "rollback"))
    parser.add_argument("--plan", type=Path, default=Path("deployment-output/attempt.json"))
    args = parser.parse_args()
    config = {key: os.environ[key] for key in CONFIG_KEYS}
    if args.phase == "config-hash":
        print(config_hash(config))
    elif args.phase == "apply":
        legal = {"staging": {"release", "redeploy"}, "prod": {"promote", "rollback"}}
        if args.tag is None or args.mode not in legal[args.target]:
            parser.error("A release tag and a supported target/mode combination are required")
        apply(args, config, args.plan)
    else:
        follow_up(args, config, args.plan)


if __name__ == "__main__":
    try:
        main()
    except (KeyError, ValueError, OSError, subprocess.SubprocessError) as error:
        sys.exit(str(error))
