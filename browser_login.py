"""Interactive Baidu login in a fresh Edge window; no cookies saved to disk."""
import os
import subprocess
import sys
import time
from pathlib import Path


def main():
    argv = sys.argv[1:]
    daily_api = '--daily-api' in argv
    if daily_api:
        argv.remove('--daily-api')
    if '--help' in argv or '-h' in argv:
        if daily_api:
            return subprocess.run([sys.executable, str(Path(__file__).with_name('collect.py')), '--help']).returncode
        from overview import run
        return run(None, ['--help'])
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
                if not daily_api:
                    import overview
                    import importlib
                    import traceback
                    while True:
                        try:
                            result = overview.run(page, argv)
                            browser.close()
                            return result
                        except Exception as exc:
                            frame = traceback.extract_tb(exc.__traceback__)[-1]
                            print('Collection stopped: '+type(exc).__name__+' at '+Path(frame.filename).name+':'+str(frame.lineno), flush=True)
                            print('Session retained in memory. Type retry to retry after fixing the issue, or Enter to quit.', flush=True)
                            if input().strip().lower() != 'retry':
                                return 2
                            importlib.reload(overview)
                env = os.environ.copy()
                env['BAIDU_COOKIE'] = '; '.join(c['name']+'='+c['value'] for c in cookies)
                result = subprocess.run([sys.executable, str(Path(__file__).with_name('collect.py')), *argv], env=env)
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
