"""One-click isolated dependency installation and interactive sample collection."""
import argparse
import os
from pathlib import Path
import subprocess
import sys
import venv


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--install-only', action='store_true')
    parser.add_argument('--venv', type=Path, default=Path(__file__).resolve().parent / '.venv')
    args, extra = parser.parse_known_args()
    if sys.version_info < (3, 10):
        print('Python 3.10 or newer is required: https://www.python.org/downloads/')
        return 2
    root = Path(__file__).resolve().parent
    env_dir = args.venv.resolve()
    executable = env_dir / ('Scripts/python.exe' if os.name == 'nt' else 'bin/python')
    if not executable.exists():
        print('Creating isolated Python environment...', flush=True)
        venv.EnvBuilder(with_pip=True).create(env_dir)
    print('Installing pinned application dependencies from PyPI...', flush=True)
    result = subprocess.run([str(executable), '-m', 'pip', 'install', '--disable-pip-version-check', '-r', str(root/'requirements-browser.txt')])
    if result.returncode:
        return result.returncode
    result = subprocess.run([str(executable), '-m', 'unittest', 'discover', '-s', 'tests', '-v'], cwd=root)
    if result.returncode or args.install_only:
        return result.returncode
    return subprocess.run([str(executable), str(root/'browser_login.py'), *extra], cwd=root).returncode


if __name__ == '__main__':
    raise SystemExit(main())
