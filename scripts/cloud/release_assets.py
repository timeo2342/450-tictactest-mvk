import argparse
import hashlib
import json
import re
import subprocess
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

TAG = re.compile(r"v[1-9][0-9]*\.(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)")
SHA = re.compile(r"[a-f0-9]{64}")
COMMIT = re.compile(r"[a-f0-9]{40}")
FRONTEND_FILES = ("app.js", "index.html", "style.css")


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":")).encode()


def digest(data):
    return hashlib.sha256(data).hexdigest()


def run(*args):
    return subprocess.run(args, check=True, stdout=subprocess.PIPE).stdout


def valid_tag(tag):
    if not isinstance(tag, str) or not TAG.fullmatch(tag):
        raise ValueError("Expected vMAJOR.MINOR.PATCH, MAJOR >= 1")
    return tag


def asset_name(component, tag):
    valid_tag(tag)
    return f"tictactest-{tag[1:]}.jar" if component == "backend" else f"frontend-{tag[1:]}.zip"


def check_component(component, data):
    if data["file"] != asset_name(component, data["tag"]):
        raise ValueError(f"Wrong artifact filename for {component}")
    if not SHA.fullmatch(data["sha256"]) or not SHA.fullmatch(data["inputs"]):
        raise ValueError(f"Invalid digest for {component}")
    return data


def pack_frontend(path):
    with ZipFile(path, "w") as archive:
        for name in FRONTEND_FILES:
            entry = ZipInfo(name)
            entry.create_system = 3
            entry.external_attr = 0o100644 << 16
            archive.writestr(entry, (Path("frontend") / name).read_bytes(), compress_type=ZIP_DEFLATED)


def create_manifest(tag, commit, build_dir):
    valid_tag(tag)
    if not COMMIT.fullmatch(commit):
        raise ValueError("Expected full tagged commit SHA")
    frontend = build_dir / asset_name("frontend", tag)
    jar = build_dir / "libs" / asset_name("backend", tag)
    pack_frontend(frontend)
    with ZipFile(jar) as archive:
        manifest = archive.read("META-INF/MANIFEST.MF").decode()
        if f"Implementation-Version: {tag[1:]}" not in manifest.splitlines():
            raise ValueError("JAR version differs from the release tag")
    backend_inputs = run(
        "git", "ls-tree", "-r", commit, "--", "src/main", "build.gradle", "settings.gradle",
        "gradle.properties", "gradle/wrapper", "gradlew", ".github/workflows/release.yml"
    )
    components = {}
    for name, path, input_hash in (
        ("backend", jar, digest(backend_inputs)), ("frontend", frontend, digest(frontend.read_bytes()))
    ):
        components[name] = {
            "file": path.name, "tag": tag, "sha256": digest(path.read_bytes()), "inputs": input_hash
        }
    data = {"schema": 1, "tag": tag, "commit": commit, "components": components}
    (build_dir / "release-manifest.json").write_bytes(canonical(data) + b"\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Package the versioned frontend and release manifest.")
    parser.add_argument("tag")
    parser.add_argument("commit")
    parser.add_argument("--build-dir", type=Path, default=Path("build"))
    args = parser.parse_args()
    create_manifest(args.tag, args.commit, args.build_dir)
