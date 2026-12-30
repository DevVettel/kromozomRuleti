"""Ödevin üç teslim dosyasını bir Git sürümünden ve özel ekip bilgilerinden paketle."""

import argparse
import base64
import io
import json
import re
import subprocess
from pathlib import Path
from urllib.parse import parse_qs, urlsplit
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


def prepare_team_members(members: object, student_ids: dict[str, str] | None) -> None:
    if not isinstance(members, list) or not members:
        raise ValueError("team_members boş olmayan bir ekip üyesi listesi olmalı.")
    for index, member in enumerate(members):
        if not isinstance(member, dict):
            raise ValueError(f"team_members[{index}] bir JSON nesnesi olmalı.")
        username = member.get("github_username")
        if student_ids is not None and isinstance(username, str):
            member["student_id"] = student_ids.get(username)
        for field in TEAM_MEMBER_FIELDS:
            if not is_nonempty_text(member.get(field)):
                hint = (
                    " Öğrenci numarasını --student-ids dosyasına yaz."
                    if field == "student_id"
                    else ""
                )
                raise ValueError(
                    f"team_members[{index}].{field} boş olmayan bir metin olmalı.{hint}"
                )


def youtube_url(value: str) -> str:
    url = urlsplit(value.strip())
    code = ""
    if url.hostname == "youtu.be":
        code = url.path.removeprefix("/")
    elif url.hostname in {"youtube.com", "www.youtube.com", "m.youtube.com"}:
        if url.path == "/watch":
            code = parse_qs(url.query).get("v", [""])[0]
        elif url.path.startswith(("/shorts/", "/embed/", "/live/")):
            code = url.path.split("/", 2)[2]
    if url.scheme != "https" or not re.fullmatch(r"[A-Za-z0-9_-]{11}", code):
        raise ValueError("demo_video_url için geçerli bir YouTube video bağlantısı gerekli.")
    return f"https://youtu.be/{code}"


def prepare_manifest(
    manifest: bytes, student_ids: dict[str, str] | None, *, draft: bool = False
) -> bytes:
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
    prepare_team_members(data.get("team_members"), student_ids)

    for field in LINK_FIELDS:
        value = data.get(field)
        if draft and field == "demo_video_url" and value is None:
            continue
        if not isinstance(value, str) or "DOLDURULACAK" in value.upper():
            raise ValueError(f"SUBMISSION.json içindeki {field} bağlantısını tamamla.")
        if field == "demo_video_url":
            youtube_url(value)
        url = urlsplit(value)
        if url.scheme not in {"http", "https"} or url.hostname in {
            None,
            "localhost",
            "127.0.0.1",
            "::1",
        }:
            raise ValueError(f"{field} için dışarıdan erişilebilir bir HTTP adresi gir.")

    if student_ids is None:
        return manifest
    return (json.dumps(data, ensure_ascii=False, indent=2) + "\n").encode("utf-8")


def read_student_ids(path: Path) -> dict[str, str]:
    if path.resolve().is_relative_to(REPO_ROOT):
        raise ValueError("Öğrenci numarası dosyasını Git deposunun dışında tut.")
    data = json.loads(path.read_bytes())
    if not isinstance(data, dict) or not all(map(is_nonempty_text, data.values())):
        raise ValueError("Öğrenci numarası dosyası GitHub kullanıcı adlarını metinlere eşlemeli.")
    return data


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


def build_submission(
    output: Path,
    student_ids: dict[str, str] | None = None,
    *,
    video_url: str | None = None,
    draft: bool = False,
) -> None:
    if draft and ("taslak" not in output.stem.lower() or video_url is not None):
        raise ValueError("Taslak arşivin adında TASLAK olmalı ve video adresi verilmemeli.")
    commit = git("rev-parse", "HEAD").decode().strip()
    snapshot = io.BytesIO(git("archive", "--format=zip", commit))
    with ZipFile(snapshot) as source:
        paths = sorted(item.filename for item in source.infolist() if not item.is_dir())
        validate_required_paths(paths)

        public_manifest = source.read("SUBMISSION.json")
        if video_url is not None:
            fields = json.loads(public_manifest)
            fields["demo_video_url"] = youtube_url(video_url)
            public_manifest = (json.dumps(fields, ensure_ascii=False, indent=2) + "\n").encode()
        manifest = prepare_manifest(public_manifest, student_ids, draft=draft)
        bundle = [f"Kromozom Ruleti | Git commit: {commit}\n"]
        for path in paths:
            name = Path(path).name
            if name == ".env" or (name.startswith(".env.") and name != ".env.example"):
                raise ValueError(f"Git sürümündeki ortam dosyasını kaldır: {path}")
            data = public_manifest if path == "SUBMISSION.json" else source.read(path)
            if Path(path).suffix.lower() == ".webp":
                content = "[WebP / Base64]\n" + base64.encodebytes(data).decode("ascii").rstrip()
            else:
                try:
                    content = data.decode("utf-8")
                except UnicodeDecodeError as error:
                    raise ValueError(
                        f"Paket yalnızca UTF-8 metin ve WebP içerir: {path}"
                    ) from error
            bundle.append(f"\n===== {path} =====\n{content}\n")

    history = git("log", "--pretty=format:%h | %ad | %an | %s", "--date=short", "--stat", commit)
    archive = io.BytesIO()
    with ZipFile(archive, "w", compression=ZIP_DEFLATED) as package:
        package.writestr("SUBMISSION.json", manifest)
        package.writestr("repo_bundle.txt", "".join(bundle))
        package.writestr("git_history.txt", history)

    with output.open("xb") as destination:
        if student_ids is not None:
            output.chmod(0o600)
        destination.write(archive.getbuffer())


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", metavar="EkipAdi_Teslim.zip", type=Path)
    parser.add_argument("--student-ids", type=Path, help="Depo dışındaki özel ekip JSON dosyası")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--demo-video-url", help="Paket için liste dışı veya açık YouTube adresi")
    mode.add_argument("--draft", action="store_true", help="Video bağlantısı bekleyen yerel taslak")
    args = parser.parse_args()
    try:
        student_ids = read_student_ids(args.student_ids) if args.student_ids else None
        build_submission(args.output, student_ids, video_url=args.demo_video_url, draft=args.draft)
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        parser.exit(1, f"Teslim paketi oluşturulamadı: {error}\n")
    label = "Yerel taslak (teslim edilmez)" if args.draft else "Teslim paketi"
    print(f"{label} oluşturuldu: {args.output}")


if __name__ == "__main__":
    main()
