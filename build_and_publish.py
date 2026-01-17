#!/usr/bin/env python3
import argparse
import glob
import shutil
import subprocess
from pathlib import Path

KEEP = 3


def run(cmd, cwd=None):
    print("+", " ".join(cmd))
    subprocess.run(cmd, cwd=cwd, check=True)


def newest_first(paths):
    return sorted(paths, key=lambda p: p.stat().st_mtime, reverse=True)


def prune(repo_dir: Path, pattern: str, keep: int):
    files = newest_first(list(repo_dir.glob(pattern)))
    for old in files[keep:]:
        print(f"Prune: {old.name}")
        old.unlink(missing_ok=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo-dir", default="/srv/http/archrepo/x86_64")
    ap.add_argument("--repo-name", default="custom")
    ap.add_argument(
        "--pkgbase",
        default="linux-shanmu",
        help="Your kernel pkgbase (default: linux-shanmu)",
    )
    args = ap.parse_args()

    build_dir = Path.cwd()
    repo_dir = Path(args.repo_dir)
    repo_dir.mkdir(parents=True, exist_ok=True)

    # 1) build
    run(["extra-x86_64-build"], cwd=build_dir)

    # 2) copy (overwrite)
    pkgs = sorted(glob.glob(str(build_dir / "*.pkg.tar.zst")))
    if not pkgs:
        raise SystemExit("ERROR: no *.pkg.tar.zst found after build")
    for pkg in pkgs:
        src = Path(pkg)
        dst = repo_dir / src.name
        print(f"Copy: {src.name} -> {dst}")
        shutil.copy2(src, dst)

    # 3) keep last 3 versions for kernel + headers (by mtime)
    prune(repo_dir, f"{args.pkgbase}-*.pkg.tar.zst", KEEP)
    prune(repo_dir, f"{args.pkgbase}-headers-*.pkg.tar.zst", KEEP)

    # 4) rebuild repo db
    for p in repo_dir.glob(f"{args.repo_name}.db*"):
        p.unlink(missing_ok=True)
    for p in repo_dir.glob(f"{args.repo_name}.files*"):
        p.unlink(missing_ok=True)

    pkg_names = [p.name for p in sorted(repo_dir.glob("*.pkg.tar.zst"))]
    run(["repo-add", "-n", f"{args.repo_name}.db.tar.gz", *pkg_names], cwd=repo_dir)

    print("\nDONE")
    print(f"Repo dir: {repo_dir}")
    print(f"Repo DB : {repo_dir / (args.repo_name + '.db.tar.gz')}")
    print(f"Kept   : {KEEP} versions for {args.pkgbase} and {args.pkgbase}-headers")


if __name__ == "__main__":
    main()
