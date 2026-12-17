"""Ödevin üç teslim dosyasını tek bir Git commit'inden paketle."""

import argparse
import io
import json
import re
import subprocess
from pathlib import Path
from urllib.parse import urlsplit
from zipfile import ZIP_DEFLATED, ZipFile

REPO_ROOT = Path(__file__).resolve().parents[1]
LINK_FIELDS = ("live_url", "health_endpoint", "repo_url", "ci_run_url", "demo_video_url")
DEMO_SEGMENTS = (
    "live_product_walkthrough",
    "core_logic_and_error_case",
    "ci_cd_and_ai_workflow",
)
TEAM_MEMBER_FIELDS = ("name", "student_id", "github_username", "role")
REQUIRED_PATHS = {
    "SUBMISSION.json",
    "README.md",
    ".env.example",
    ".github/workflows/ci.yml",
    "docs/01_PRD.md",
    "docs/02_ARCHITECTURE.md",
    "docs/03_AI_WORKFLOW.md",
    "docs/04_TEST_REPORT.md",
}
ALTERNATIVE_PATHS = (
    ("AGENTS.md", ".cursorrules", "CLAUDE.md"),
    ("Dockerfile", "docker-compose.yml"),
)
REQUIRED_DIRECTORIES = ("src/", "tests/")


def git(*args: str) -> bytes:
    return subprocess.check_output(["git", *args], cwd=REPO_ROOT)


def is_nonempty_text(value: object) -> bool:
    return isinstance(value, str) and bool(value.strip())


def validate_demo_timestamps(timestamps: object) -> None:
    if not isinstance(timestamps, dict):
        raise ValueError("demo_timestamps bir JSON nesnesi olmalı.")
    for segment in DEMO_SEGMENTS:
        value = timestamps.get(segment)
        if not isinstance(value, str) or not re.fullmatch(r"[0-9]+:[0-5][0-9]", value):
            raise ValueError(f"demo_timestamps.{segment} dakika:saniye biçiminde olmalı.")


def validate_team_members(members: object) -> None:
    if not isinstance(members, list) or not members:
        raise ValueError("team_members boş olmayan bir ekip üyesi listesi olmalı.")
    for index, member in enumerate(members):
        if not isinstance(member, dict):
            raise ValueError(f"team_members[{index}] bir JSON nesnesi olmalı.")
        for field in TEAM_MEMBER_FIELDS:
            if not is_nonempty_text(member.get(field)):
                raise ValueError(f"team_members[{index}].{field} boş olmayan bir metin olmalı.")


def validate_manifest(manifest: bytes) -> None:
    data = json.loads(manifest)
    if not isinstance(data, dict):
        raise ValueError("SUBMISSION.json bir JSON nesnesi olmalı.")
    if not is_nonempty_text(data.get("project_name")):
        raise ValueError("project_name boş olmayan bir metin olmalı.")
    for field in ("tech_stack", "ai_tools_used"):
        items = data.get(field)
        if not isinstance(items, list) or not items or not all(map(is_nonempty_text, items)):
            raise ValueError(f"{field} boş olmayan metinlerden oluşan bir liste olmalı.")

    validate_demo_timestamps(data.get("demo_timestamps"))
    validate_team_members(data.get("team_members"))

    for field in LINK_FIELDS:
        value = data.get(field)
        if not isinstance(value, str) or "DOLDURULACAK" in value.upper():
            raise ValueError(f"SUBMISSION.json içindeki {field} bağlantısını tamamla.")
        url = urlsplit(value)
        if url.scheme not in {"http", "https"} or url.hostname in {
            None,
            "localhost",
            "127.0.0.1",
            "::1",
        }:
            raise ValueError(f"{field} için dışarıdan erişilebilir bir HTTP adresi gir.")


def validate_required_paths(paths: list[str]) -> None:
    path_set = set(paths)
    missing = sorted(REQUIRED_PATHS - path_set)
    for alternatives in ALTERNATIVE_PATHS:
        if path_set.isdisjoint(alternatives):
            missing.append(" veya ".join(alternatives))
    for directory in REQUIRED_DIRECTORIES:
        if not any(path.startswith(directory) for path in paths):
            missing.append(directory)
    if missing:
        raise ValueError(f"Git sürümünde eksik dosya veya dizinler: {', '.join(missing)}")


def build_submission(output: Path) -> None:
    commit = git("rev-parse", "HEAD").decode().strip()
    snapshot = io.BytesIO(git("archive", "--format=zip", commit))
    with ZipFile(snapshot) as source:
        paths = sorted(item.filename for item in source.infolist() if not item.is_dir())
        validate_required_paths(paths)

        manifest = source.read("SUBMISSION.json")
        validate_manifest(manifest)
        bundle = [f"Kromozom Ruleti | Git commit: {commit}\n"]
        for path in paths:
            name = Path(path).name
            if name == ".env" or (name.startswith(".env.") and name != ".env.example"):
                raise ValueError(f"Git sürümündeki ortam dosyasını kaldır: {path}")
            try:
                content = source.read(path).decode("utf-8")
            except UnicodeDecodeError as error:
                raise ValueError(f"Paket yalnızca UTF-8 metin dosyaları içerir: {path}") from error
            bundle.append(f"\n===== {path} =====\n{content}\n")

    history = git("log", "--pretty=format:%h | %ad | %an | %s", "--date=short", "--stat", commit)
    archive = io.BytesIO()
    with ZipFile(archive, "w", compression=ZIP_DEFLATED) as package:
        package.writestr("SUBMISSION.json", manifest)
        package.writestr("repo_bundle.txt", "".join(bundle))
        package.writestr("git_history.txt", history)

    with output.open("xb") as destination:
        destination.write(archive.getbuffer())


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", metavar="EkipAdi_Teslim.zip", type=Path)
    args = parser.parse_args()
    try:
        build_submission(args.output)
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        parser.exit(1, f"Teslim paketi oluşturulamadı: {error}\n")
    print(f"Teslim paketi oluşturuldu: {args.output}")


if __name__ == "__main__":
    main()
