"""Interactive Baidu login in a fresh Edge window; no cookies saved to disk."""
import os
import subprocess
import sys
import time
from pathlib import Path


def main():
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        browser = p.chromium.launch(channel='msedge', headless=False)
        context = browser.new_context()
        page = context.new_page()
        page.goto('https://index.baidu.com/', wait_until='domcontentloaded', timeout=60000)
        print('Please sign in to Baidu in the new Edge window. Session stays in memory.', flush=True)
        deadline = time.monotonic() + 600
        while time.monotonic() < deadline:
            cookies = context.cookies('https://index.baidu.com/')
            if any(c['name'] in ('BDUSS', 'BDUSS_BFESS') and c['value'] for c in cookies):
                print('Baidu login detected. Starting collector.', flush=True)
                env = os.environ.copy()
                env['BAIDU_COOKIE'] = '; '.join(c['name']+'='+c['value'] for c in cookies)
                result = subprocess.run([sys.executable, str(Path(__file__).with_name('collect.py')), *sys.argv[1:]], env=env)
                browser.close()
                return result.returncode
            page.wait_for_timeout(2000)
        browser.close()
        print('Login timed out; no credentials saved.', flush=True)
        return 2


if __name__ == '__main__':
    try:
        raise SystemExit(main())
    except Exception as exc:
        print('Browser login stopped: '+type(exc).__name__, file=sys.stderr)
        raise SystemExit(2)
