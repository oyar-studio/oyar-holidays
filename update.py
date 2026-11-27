import os
import json
import urllib.request
import urllib.parse
import datetime
import time
import pathlib

key = os.environ['DATA_GO_KR_SERVICE_KEY']
now = datetime.date.today().year

p = pathlib.Path('holidays.json')

old = json.loads(p.read_text(encoding='utf-8')) if p.exists() else {
    'schema': 1,
    'years': {}
}

years = dict(old['years'])

for year in range(now - 1, now + 3):
    days = {}

    for month in range(1, 13):
        q = urllib.parse.urlencode({
            'serviceKey': key,
            'solYear': year,
            'solMonth': f'{month:02}',
            '_type': 'json',
            'numOfRows': 100
        })

        url = (
            'https://apis.data.go.kr/B090041/openapi/'
            'service/SpcdeInfoService/getRestDeInfo?' + q
        )

        try:
            with urllib.request.urlopen(url, timeout=30) as r:
                data = json.load(r)['response']
        except Exception as e:
            print(f'Failed year: {year}, month: {month}')
            print(f'Error type: {type(e).__name__}')
            print(f'HTTP status: {getattr(e, "code", "N/A")}')
            raise RuntimeError('Holiday API request failed') from None

        if str(data['header']['resultCode']) not in ('00', '0'):
            raise RuntimeError('API response error')

        b = data['body']
        items = b.get('items') or {}
        rows = items.get('item', []) if isinstance(items, dict) else []

        if isinstance(rows, dict):
            rows = [rows]

        if len(rows) != int(b['totalCount']):
            raise RuntimeError('Incomplete response')

        for row in rows:
            if row.get('isHoliday') != 'Y':
                continue

            date = datetime.datetime.strptime(
                str(row['locdate']), '%Y%m%d'
            ).date()

            if date.year != year or date.month != month:
                raise RuntimeError('Unexpected date')

            k = date.strftime('%m-%d')
            name = str(row['dateName'])

            days[k] = days[k] + ' / ' + name if k in days else name

        time.sleep(0.1)

    if not {'01-01', '03-01', '08-15', '12-25'}.issubset(days):
        if year <= now:
            raise RuntimeError('Incomplete year')
        continue

    years[str(year)] = days

p.write_text(
    json.dumps(
        {'schema': 1, 'years': years},
        ensure_ascii=False,
        indent=2
    ) + '\n',
    encoding='utf-8'
)

print('OYAR Calendar holiday update completed.')
