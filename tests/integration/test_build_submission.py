import base64
import json
import shutil
import subprocess
import sys
from pathlib import Path
from zipfile import ZipFile

import pytest


@pytest.fixture
def submission_repo(tmp_path: Path) -> Path:
    tmp_path = tmp_path / "repo"
    tmp_path.mkdir()
    subprocess.run(["git", "init", "--quiet", "--template="], cwd=tmp_path, check=True)
    script = "scripts/build_submission.py"
    project_root = Path(__file__).resolve().parents[2]
    (tmp_path / script).parent.mkdir()
    shutil.copyfile(project_root / script, tmp_path / script)
    for name in (
        "README.md",
        "AGENTS.md",
        "Dockerfile",
        ".env.example",
        ".github/workflows/ci.yml",
        "docs/01_PRD.md",
        "docs/02_ARCHITECTURE.md",
        "docs/03_AI_WORKFLOW.md",
        "docs/04_TEST_REPORT.md",
        "src/app.py",
        "tests/test_app.py",
    ):
        path = tmp_path / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("Test dosyası\n", encoding="utf-8")

    manifest = {
        "project_name": "Örnek Proje",
        "live_url": "https://example.org",
        "health_endpoint": "https://example.org/health",
        "repo_url": "https://github.com/example/project",
        "ci_run_url": "https://github.com/example/project/actions/runs/1",
        "demo_video_url": "https://youtu.be/AbCdEf01234",
        "demo_timestamps": {
            "live_product_walkthrough": "00:15",
            "core_logic_and_error_case": "01:40",
            "ci_cd_and_ai_workflow": "03:10",
        },
        "tech_stack": ["Python"],
        "ai_tools_used": ["Codex"],
        "team_members": [
            {
                "name": "Örnek Öğrenci",
                "student_id": "001",
                "github_username": "example",
                "role": "API",
            }
        ],
    }
    (tmp_path / "SUBMISSION.json").write_text(json.dumps(manifest), encoding="utf-8")
    return tmp_path


def build_package(repo: Path, *args: str) -> subprocess.CompletedProcess[str]:
    subprocess.run(["git", "add", "--all"], cwd=repo, check=True)
    subprocess.run(
        [
            "git",
            "-c",
            "user.name=Test",
            "-c",
            "user.email=test@example.org",
            "-c",
            "commit.gpgsign=false",
            "commit",
            "--quiet",
            "-m",
            "Teslim",
        ],
        cwd=repo,
        check=True,
    )
    return subprocess.run(
        [sys.executable, "scripts/build_submission.py", "Teslim.zip", *args],
        cwd=repo,
        capture_output=True,
        text=True,
        check=False,
    )


@pytest.mark.parametrize(
    ("field", "value", "error_field"),
    [
        ("project_name", "  ", "project_name"),
        ("tech_stack", "Python", "tech_stack"),
        ("ai_tools_used", [], "ai_tools_used"),
        ("team_members", [{"name": "Örnek Öğrenci"}], "team_members[0].student_id"),
        (
            "team_members",
            [{"name": "Örnek Öğrenci", "student_id": None, "github_username": "example"}],
            "--student-ids",
        ),
        ("demo_timestamps", {}, "demo_timestamps.live_product_walkthrough"),
        (
            "demo_timestamps",
            {"live_product_walkthrough": "00:60"},
            "demo_timestamps.live_product_walkthrough",
        ),
    ],
)
def test_build_submission_rejects_incomplete_manifest(
    submission_repo: Path, field: str, value: object, error_field: str
) -> None:
    manifest = submission_repo / "SUBMISSION.json"
    data = json.loads(manifest.read_text(encoding="utf-8"))
    data[field] = value
    manifest.write_text(json.dumps(data), encoding="utf-8")

    result = build_package(submission_repo)

    assert result.returncode == 1, result.stdout
    assert error_field in result.stderr
    assert not (submission_repo / "Teslim.zip").exists()


@pytest.mark.parametrize(
    ("name", "error_path"),
    [
        ("README.md", "README.md"),
        (".env.example", ".env.example"),
        ("AGENTS.md", "AGENTS.md veya .cursorrules veya CLAUDE.md"),
        ("Dockerfile", "Dockerfile veya docker-compose.yml"),
        ("src/app.py", "src/"),
        ("tests/test_app.py", "tests/"),
    ],
)
def test_build_submission_rejects_missing_project_files(
    submission_repo: Path, name: str, error_path: str
) -> None:
    (submission_repo / name).unlink()

    result = build_package(submission_repo)

    assert result.returncode == 1, result.stdout
    assert error_path in result.stderr
    assert not (submission_repo / "Teslim.zip").exists()


def test_build_submission_accepts_assignment_alternatives(submission_repo: Path) -> None:
    (submission_repo / "AGENTS.md").rename(submission_repo / "CLAUDE.md")
    (submission_repo / "Dockerfile").rename(submission_repo / "docker-compose.yml")

    result = build_package(submission_repo)

    assert result.returncode == 0, result.stderr
    with ZipFile(submission_repo / "Teslim.zip") as archive:
        assert set(archive.namelist()) == {"SUBMISSION.json", "repo_bundle.txt", "git_history.txt"}
        assert archive.read("SUBMISSION.json") == (submission_repo / "SUBMISSION.json").read_bytes()


def test_build_submission_keeps_private_student_ids_out_of_source_bundle(
    submission_repo: Path, tmp_path: Path
) -> None:
    manifest = submission_repo / "SUBMISSION.json"
    data = json.loads(manifest.read_text(encoding="utf-8"))
    data["team_members"][0]["student_id"] = None
    manifest.write_text(json.dumps(data), encoding="utf-8")

    student_id = "123456789"
    student_ids = tmp_path / "private-student-ids.json"
    student_ids.write_text(json.dumps({"example": student_id}), encoding="utf-8")

    result = build_package(submission_repo, "--student-ids", str(student_ids))

    assert result.returncode == 0, result.stderr
    with ZipFile(submission_repo / "Teslim.zip") as archive:
        packaged_manifest = json.loads(archive.read("SUBMISSION.json"))
        assert packaged_manifest["team_members"][0]["student_id"] == student_id
        assert student_id.encode() not in archive.read("repo_bundle.txt")
        assert student_id.encode() not in archive.read("git_history.txt")
    assert json.loads(manifest.read_bytes())["team_members"][0]["student_id"] is None


def test_build_submission_keeps_webp_assets_in_the_text_bundle(submission_repo: Path) -> None:
    asset = "src/frontend/src/assets/banner.webp"
    image = b"RIFF\x04\x00\x00\x00WEBP\xff"
    path = submission_repo / asset
    path.parent.mkdir(parents=True)
    path.write_bytes(image)

    result = build_package(submission_repo)

    assert result.returncode == 0, result.stderr
    with ZipFile(submission_repo / "Teslim.zip") as archive:
        bundle = archive.read("repo_bundle.txt").decode()
        encoded = bundle.split(f"===== {asset} =====\n[WebP / Base64]\n", 1)[1]
        assert base64.b64decode(encoded.split("\n\n", 1)[0]) == image


def test_video_override_is_applied_to_bundle_and_private_manifest(submission_repo: Path) -> None:
    path = submission_repo / "SUBMISSION.json"
    data = json.loads(path.read_bytes())
    data["demo_video_url"] = None
    path.write_text(json.dumps(data), encoding="utf-8")
    result = build_package(
        submission_repo, "--demo-video-url", "https://www.youtube.com/watch?v=ABC12345678&t=75"
    )
    assert result.returncode == 0, result.stderr
    with ZipFile(submission_repo / "Teslim.zip") as archive:
        link = "https://youtu.be/ABC12345678"
        assert json.loads(archive.read("SUBMISSION.json"))["demo_video_url"] == link
        assert link.encode() in archive.read("repo_bundle.txt")
    assert json.loads(path.read_bytes())["demo_video_url"] is None


@pytest.mark.parametrize(
    "value", [None, "https://youtu.be/eksik", "https://youtube.com.example.org/watch?v=ABC12345678"]
)
def test_submission_needs_youtube_video(submission_repo: Path, value: str | None) -> None:
    path = submission_repo / "SUBMISSION.json"
    data = json.loads(path.read_bytes())
    data["demo_video_url"] = value
    path.write_text(json.dumps(data), encoding="utf-8")
    result = build_package(submission_repo)
    assert result.returncode == 1
    assert "demo_video_url" in result.stderr
    assert not (submission_repo / "Teslim.zip").exists()


def test_draft_is_clearly_labelled(submission_repo: Path) -> None:
    path = submission_repo / "SUBMISSION.json"
    data = json.loads(path.read_bytes())
    data["demo_video_url"] = None
    path.write_text(json.dumps(data), encoding="utf-8")
    result = build_package(submission_repo, "--draft")
    assert result.returncode == 1
    assert "TASLAK" in result.stderr
    subprocess.run(
        [sys.executable, "scripts/build_submission.py", "TASLAK.zip", "--draft"],
        cwd=submission_repo,
        check=True,
    )
    with ZipFile(submission_repo / "TASLAK.zip") as archive:
        assert json.loads(archive.read("SUBMISSION.json"))["demo_video_url"] is None
