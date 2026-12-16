"""Ödevin üç teslim dosyasını tek bir Git commit'inden paketle."""

import argparse
import io
import json
import subprocess
from pathlib import Path
from urllib.parse import urlsplit
from zipfile import ZIP_DEFLATED, ZipFile

REPO_ROOT = Path(__file__).resolve().parents[1]
LINK_FIELDS = ("live_url", "health_endpoint", "repo_url", "ci_run_url", "demo_video_url")
REQUIRED_PATHS = {
    "SUBMISSION.json",
    "Dockerfile",
    ".github/workflows/ci.yml",
    "docs/01_PRD.md",
    "docs/02_ARCHITECTURE.md",
    "docs/03_AI_WORKFLOW.md",
    "docs/04_TEST_REPORT.md",
}


def git(*args: str) -> bytes:
    return subprocess.check_output(["git", *args], cwd=REPO_ROOT)


def validate_links(manifest: bytes) -> None:
    data = json.loads(manifest)
    if not isinstance(data, dict):
        raise ValueError("SUBMISSION.json bir JSON nesnesi olmalı.")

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


def build_submission(output: Path) -> None:
    commit = git("rev-parse", "HEAD").decode().strip()
    snapshot = io.BytesIO(git("archive", "--format=zip", commit))
    with ZipFile(snapshot) as source:
        paths = sorted(item.filename for item in source.infolist() if not item.is_dir())
        if missing := REQUIRED_PATHS.difference(paths):
            raise ValueError(f"Git sürümünde eksik dosyalar: {', '.join(sorted(missing))}")

        manifest = source.read("SUBMISSION.json")
        validate_links(manifest)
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
