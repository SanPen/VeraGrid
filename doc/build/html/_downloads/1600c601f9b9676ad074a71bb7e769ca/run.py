"""Run this OpenDSS feature benchmark from any working directory."""

from pathlib import Path
import runpy


def main() -> None:
    """Run this case with the locally built OpenDSS-C executable."""
    case: Path = Path(__file__).resolve().parent
    base: Path = case.parents[2]
    executable: Path = (base / '../../../../GitHub/OpenDSS-C/OpenDSSC').resolve()
    namespace = runpy.run_path(str(base / 'feature_benchmarks.py'))
    namespace['run_case'](case, executable)


if __name__ == '__main__':
    main()
