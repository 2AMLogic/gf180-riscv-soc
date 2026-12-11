"""Validate ACT4 output paths before Make starts the build. Print the simulation directory."""
import argparse
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sim")
    parser.add_argument("--negative", action="store_true")
    parser.add_argument("--report", type=Path)
    args = parser.parse_args()
    repo = Path(__file__).resolve().parents[2]
    try:
        sim = Path(args.sim).resolve()
        dirs = [sim]
        files = [Path(f"{sim}.request.json")]
        if args.negative:
            negative = Path(f"{sim}-negative")
            dirs.append(negative)
            files.extend(Path(f"{negative}{suffix}") for suffix in (".request.json", ".json", ".log.txt"))
        if args.report:
            files.append(args.report)
        for directory in dirs:
            resolved = directory.resolve()
            if not resolved.is_relative_to(repo) or len(resolved.relative_to(repo).parts) != 3:
                parser.error(f"{directory} must be three directories below the repository root {repo}")
        for file in files:
            if not file.resolve().is_relative_to(repo):
                parser.error(f"{file} resolves outside the repository root {repo}")
    except (OSError, RuntimeError) as error:
        parser.error(str(error))
    print(sim)


if __name__ == "__main__":
    main()
