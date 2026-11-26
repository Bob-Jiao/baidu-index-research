"""Collect the visible search overview table using a user-authenticated page."""
import argparse
import json
import re
import time
from datetime import date, datetime, timezone
from pathlib import Path
from urllib.parse import quote, urlsplit, parse_qs
from collect import save_csv

FIELDS = ('overall_daily_mean', 'mobile_daily_mean', 'overall_yoy',
          'overall_period_change', 'mobile_yoy', 'mobile_period_change')


def parse_table(text, keyword, province, period):
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    if not lines or '整体日均值' not in lines[0] or '移动日均值' not in lines[0]:
        raise ValueError('unexpected overview headers')
    if len(lines) != 2:
        raise ValueError('expected one keyword row')
    cells = [value.strip() for value in lines[1].split('\t')]
    if len(cells) != 7 or cells[0].casefold() != keyword.casefold():
        raise ValueError('unexpected keyword row')
    dates = re.findall(r'\d{4}-\d{2}-\d{2}', period)
    if len(dates) != 2 or date.fromisoformat(dates[0]) > date.fromisoformat(dates[1]):
        raise ValueError('unexpected period')
    row = dict(province=province, keyword=cells[0], start=dates[0], end=dates[1])
    for field, value in zip(FIELDS, cells[1:]):
        if field.endswith('daily_mean'):
            clean = value.replace(',', '')
            if not clean.isdigit():
                raise ValueError('missing or invalid mean; refusing zero fill')
            row[field] = int(clean)
        else:
            if value not in ('-', '--') and not re.fullmatch(r'-?\d+(?:\.\d+)?%', value):
                raise ValueError('unexpected percentage')
            row[field] = '' if value in ('-', '--') else value
    return row


def collect_overviews(page, keyword, provinces, output):
    # Use a new page per province so a previous province's table cannot be reused.
    run_dir = output / datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    results = []
    for province in provinces:
        print('Opening province: '+province, flush=True)
        tab = page.context.new_page()
        completed = False
        # Only endpoint paths and HTTP status, never query strings or headers.
        tab.on('response', lambda response: print('Baidu endpoint: '+urlsplit(response.url).path+' HTTP '+str(response.status), flush=True)
               if urlsplit(response.url).hostname == 'index.baidu.com' and '/api/' in urlsplit(response.url).path else None)
        try:
            tab.goto('https://index.baidu.com/v2/main/index.html#/trend/' + quote(keyword)
                     + '?words=' + quote(keyword), wait_until='domcontentloaded', timeout=60000)
            table = tab.get_by_role('table').first
            print('Waiting for visible keyword table', flush=True)
            table.get_by_role('cell', name=keyword, exact=True).wait_for(timeout=60000)
            if province != '全国':
                print('Selecting province', flush=True)
                tab.get_by_role('button', name='全国 ▾', exact=True).first.click()
                # A completed index response is required after the selection.
                from qdata.baidu_index.config import PROVINCE_CODE
                with tab.expect_response(lambda r: '/api/SearchApi/index' in r.url
                        and parse_qs(urlsplit(r.url).query).get('area') == [str(PROVINCE_CODE[province])], timeout=60000) as response:
                    tab.get_by_text(province, exact=True).click()
                    if province not in ('北京', '上海', '天津', '重庆'):
                        tab.get_by_text('所有城市', exact=True).click()
                if response.value.status != 200 or response.value.json().get('status') != 0:
                    raise ValueError('province request rejected')
                tab.get_by_role('button', name=province+' ▾', exact=True).wait_for()
            # Response arrival precedes Vue rendering; require stable visible text.
            print('Reading visible overview', flush=True)
            previous = None
            stable = 0
            for _ in range(15):
                tab.wait_for_timeout(1000)
                current = table.inner_text()
                stable = stable + 1 if current == previous else 0
                previous = current
                if stable >= 2:
                    break
            else:
                raise ValueError('overview did not settle')
            period = tab.get_by_role('button', name=re.compile(r'^\d{4}-\d{2}-\d{2} ~')).first.inner_text()
            row = parse_table(current, keyword, province, period)
            row['collected_at_utc'] = datetime.now(timezone.utc).isoformat()
            row['method'] = 'playwright_visible_table'
            results.append(row)
            save_csv(run_dir/'overview.csv', results)
            (run_dir/'metadata.json').write_text(json.dumps(dict(source_url=tab.url,
                method='playwright_visible_table', metric='search attention, not users or adoption rate',
                rows=len(results), period='website default; exact dates recorded in CSV'), ensure_ascii=False, indent=2), encoding='utf-8')
            print(f'{province}: overall={row["overall_daily_mean"]}, mobile={row["mobile_daily_mean"]}; {run_dir}', flush=True)
            completed = True
        finally:
            if completed:
                tab.close()
            else:
                print('Failed page retained for visual diagnosis. No row exported for this province.', flush=True)
        time.sleep(10)
    return 0


def run(page, argv):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--keyword', default='deepseek')
    parser.add_argument('--provinces', nargs='+', default=['北京', '广东', '浙江'])
    parser.add_argument('--output', type=Path, default=Path('data'))
    args = parser.parse_args(argv)
    from qdata.baidu_index.config import PROVINCE_CODE
    if any(p != '全国' and p not in PROVINCE_CODE for p in args.provinces):
        parser.error('unknown province')
    return collect_overviews(page, args.keyword, list(dict.fromkeys(args.provinces)), args.output)
