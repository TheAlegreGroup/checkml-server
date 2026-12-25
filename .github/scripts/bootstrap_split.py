"""CI-only bootstrap for the coordinated first package release.

Production installs always use requirements.txt. PR checks may test reviewed
source branches until the declared CheckML release is available on PyPI.
"""
import json
from pathlib import Path
import subprocess
import sys
from urllib.error import HTTPError
from urllib.request import urlopen


def main():
    root = Path(__file__).resolve().parents[2]
    registry = json.loads((root / 'checkml_versions.json').read_text(encoding='utf-8'))
    version = registry['default']
    try:
        with urlopen(f'https://pypi.org/pypi/checkml/{version}/json', timeout=30):
            return 0
    except HTTPError as error:
        if error.code != 404:
            raise
    sources = [
        'robert @ git+https://github.com/TheAlegreGroup/robert.git@update-checkml-public-url',
        'checkml @ git+https://github.com/TheAlegreGroup/checkml.git@split-checkml-package',
    ]
    print('PR validation: the first independent release is unpublished; installing coordinated source branches.', flush=True)
    subprocess.run([sys.executable, '-m', 'pip', 'install', *sources], check=True)
    subprocess.run([sys.executable, '-m', 'pip', 'check'], check=True)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
