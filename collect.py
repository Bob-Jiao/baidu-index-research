"""Small, sequential Baidu search-index collector; credentials stay local."""
import argparse
import csv
import json
import os
import sys
import time
from datetime import date, timedelta, datetime, timezone
from pathlib import Path


def decode_rows(payload, key, keyword, area, start, end):
    from qdata.baidu_index.common import decrypt_func
    result = []
    for item in payload['data']['userIndexes']:
        for device in ('all', 'pc', 'wise'):
            series = item.get(device)
            if not series:
                raise ValueError('missing device series')
            first = date.fromisoformat(series['startDate'])
            last = date.fromisoformat(series['endDate'])
            if first != start or last != end:
                raise ValueError('returned date coverage differs from request')
            values = decrypt_func(key, series['data'])
            if len(values) != (last - first).days + 1:
                raise ValueError('incomplete series; refusing to fill zeros')
            for offset, value in enumerate(values):
                if value and (not value.isdigit()):
                    raise ValueError('unexpected index value')
                result.append(dict(province=area, keyword=keyword,
                    date=(first + timedelta(days=offset)).isoformat(),
                    device=device, search_index=value,
                    missing=int(value == '')))
    if len(result) != ((end - start).days + 1) * 3:
        raise ValueError('unexpected number of keyword series')
    return result


def save_csv(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix('.tmp')
    with temp.open('w', encoding='utf-8-sig', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    temp.replace(path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--keyword', default='DeepSeek')
    parser.add_argument('--provinces', nargs='+', default=['北京', '广东'])
    today_china = datetime.now(timezone(timedelta(hours=8))).date()
    parser.add_argument('--start', default=(today_china-timedelta(days=7)).isoformat())
    parser.add_argument('--end', default=(today_china-timedelta(days=1)).isoformat())
    parser.add_argument('--cookie-file', type=Path)
    parser.add_argument('--anonymous-probe', action='store_true')
    parser.add_argument('--output', type=Path, default=Path('data'))
    args = parser.parse_args()
    start, end = date.fromisoformat(args.start), date.fromisoformat(args.end)
    if not 0 <= (end-start).days <= 30:
        parser.error('Use one date window of at most 31 days.')
    if not args.keyword.strip():
        parser.error('keyword must not be empty')
    from qdata.baidu_index.config import PROVINCE_CODE
    from qdata.baidu_index import common
    provinces = list(dict.fromkeys(args.provinces))
    if any(p not in PROVINCE_CODE for p in provinces):
        parser.error('unknown province; use short Chinese names such as 北京 广东')
    cookie = (args.cookie_file.read_text(encoding='utf-8-sig').strip()
              if args.cookie_file else os.environ.get('BAIDU_COOKIE', '').strip())
    if not cookie and not args.anonymous_probe:
        parser.error('Baidu session required: use local --cookie-file or BAIDU_COOKIE; never paste it into chat.')
    # Do not use the upstream formatter: it converts missing data to zero.
    import requests
    from urllib.parse import urlencode
    for position, province in enumerate(provinces):
        if position:
            time.sleep(10)
        params = dict(word=json.dumps([[dict(name=args.keyword, wordType=1)]], ensure_ascii=False),
                      startDate=start.isoformat(), endDate=end.isoformat(), area=PROVINCE_CODE[province])
        headers = dict(common.headers)
        headers['Cookie'] = cookie
        headers['Cipher-Text'] = common.get_cipher_text(args.keyword)
        try:
            response = requests.get('https://index.baidu.com/api/SearchApi/index?' + urlencode(params),
                                    headers=headers, timeout=30, allow_redirects=False)
            if response.status_code != 200:
                print(f'Stopped: HTTP {response.status_code}; no automatic retry.', file=sys.stderr)
                return 2
            payload = response.json()
            status = payload.get('status')
            if status != 0:
                # Never log response text: upstream errors can contain session details.
                safe_status = status if isinstance(status, int) else 'unknown'
                print(f'Stopped: Baidu status={safe_status}. Login, verification or access may be required.', file=sys.stderr)
                return 2
            if args.anonymous_probe:
                print('Anonymous request accepted; run authenticated collection after reviewing access.')
                return 0
            key_response = requests.get('https://index.baidu.com/Interface/api/ptbk',
                params={'uniqid': payload['data']['uniqid']}, headers={k:v for k,v in headers.items() if k != 'Cipher-Text'},
                timeout=30, allow_redirects=False)
            key_response.raise_for_status()
            key_payload = key_response.json()
            if key_payload.get('status') != 0:
                raise ValueError('key request rejected')
            rows = decode_rows(payload, key_payload['data'], args.keyword, province, start, end)
            # User-controlled keyword is not interpolated into a filename.
            run_dir = args.output / datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
            save_csv(run_dir / f'{PROVINCE_CODE[province]}.csv', rows)
            metadata = dict(keyword=args.keyword, province=province, area_code=PROVINCE_CODE[province],
                start=args.start, end=args.end, collected_at_utc=datetime.now(timezone.utc).isoformat(),
                source='Baidu search index', sdk='qdata==0.3.0', rows=len(rows),
                missing_values=sum(r['missing'] for r in rows))
            (run_dir/'metadata.json').write_text(json.dumps(metadata, ensure_ascii=False, indent=2), encoding='utf-8')
            print(f'{province}: {len(rows)} rows saved to {run_dir}')
        except Exception as exc:
            print(f'Stopped: {type(exc).__name__}; credentials and raw responses withheld. Earlier output retained.', file=sys.stderr)
            return 2
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
