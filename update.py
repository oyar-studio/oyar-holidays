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
updated = 0


def fetch_month(year, month):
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

    for attempt in range(1, 4):
        try:
            with urllib.request.urlopen(url, timeout=20) as r:
                data = json.load(r)['response']

            if str(data['header']['resultCode']) not in ('00', '0'):
                raise RuntimeError('API response error')

            body = data['body']
            items = body.get('items') or {}
            rows = items.get('item', []) if isinstance(items, dict) else []

            if isinstance(rows, dict):
                rows = [rows]

            if len(rows) != int(body['totalCount']):
                raise RuntimeError('Incomplete response')

            days = {}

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

            return days

        except Exception as e:
            print(
                f'Retry {attempt}/3: {year}-{month:02} '
                f'{type(e).__name__}',
                flush=True
            )

            if attempt < 3:
                time.sleep(attempt * 3)

    return None


for year in range(now - 1, now + 3):
    days = {}
    complete = True

    for month in range(1, 13):
        result = fetch_month(year, month)

        if result is None:
            complete = False
            print(f'Skipped year: {year}', flush=True)
            break

        days.update(result)
        time.sleep(0.3)

    required = {'01-01', '03-01', '08-15', '12-25'}

    if complete and required.issubset(days):
        years[str(year)] = days
        updated += 1
        print(f'Updated {year}: {len(days)} holidays', flush=True)
    else:
        print(f'Preserved previous data for {year}', flush=True)

if updated == 0:
    raise RuntimeError('No holiday years updated')

output = {
    'schema': 1,
    'years': years
}

temp = p.with_suffix('.tmp')

temp.write_text(
    json.dumps(output, ensure_ascii=False, indent=2) + '\n',
    encoding='utf-8'
)

temp.replace(p)

print(f'Holiday update completed: {updated} years')
