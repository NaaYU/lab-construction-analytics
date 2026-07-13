import json
import time
import re
from pathlib import Path

import pandas as pd
import requests
from tqdm import tqdm

BASE = Path(__file__).parent
CACHE = BASE / 'data/scraped/finance.json'
LOG = BASE / 'data/scraped/progress.log'
SAMPLE = BASE / 'data/processed/companies_sample_2000.csv'

session = requests.Session()
session.headers.update({
    'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36',
    'Accept': 'application/json, text/plain, */*',
    'Accept-Language': 'ru-RU,ru;q=0.9',
    'Referer': 'https://bo.nalog.gov.ru/',
})


def clean_inn(val):
    return re.sub(r'\D', '', str(val).split('.')[0])


def get_org_id(inn):
    for attempt in range(3):
        try:
            r = session.get(
                'https://bo.nalog.gov.ru/advanced-search/organizations/search',
                params={'query': inn, 'page': 0, 'size': 10},
                timeout=25,
            )
            if r.status_code == 429:
                time.sleep(5 * (attempt + 1))
                continue
            if not r.ok:
                return None
            data = r.json().get('content') or []
            for item in data:
                item_inn = re.sub(r'\D', '', str(item.get('inn', '')))
                if item_inn == inn:
                    return item['id']
            if data:
                return data[0]['id']
            return None
        except requests.RequestException:
            time.sleep(2 * (attempt + 1))
    return None


def get_bfo(org_id):
    for attempt in range(3):
        try:
            r = session.get(
                f'https://bo.nalog.gov.ru/nbo/organizations/{org_id}/bfo/',
                timeout=25,
            )
            if r.status_code == 429:
                time.sleep(5 * (attempt + 1))
                continue
            if not r.ok:
                return []
            return r.json()
        except requests.RequestException:
            time.sleep(2 * (attempt + 1))
    return []


def parse_fin(bfo_list):
    rows = []
    for b in bfo_list:
        corr = None
        for tc in b.get('typeCorrections', []):
            corr = tc.get('correction')
            if corr:
                break
        if not corr:
            continue
        fr = corr.get('financialResult') or {}
        rows.append({
            'year': int(b['period']),
            'revenue': fr.get('current2110'),
            'net_profit': fr.get('current2400'),
            'ebitda': (fr.get('current2300') or 0) + (fr.get('current2330') or 0) + (fr.get('current2420') or 0),
            'gain_sum': b.get('gainSum'),
        })
    return rows


def save(data):
    CACHE.parent.mkdir(parents=True, exist_ok=True)
    with open(CACHE, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False)


def log(msg):
    CACHE.parent.mkdir(parents=True, exist_ok=True)
    with open(LOG, 'a', encoding='utf-8') as f:
        f.write(msg + '\n')


def main():
    df = pd.read_csv(SAMPLE, dtype={'ИНН': str})
    inns = [clean_inn(x) for x in df['ИНН'].tolist()]

    if CACHE.exists():
        with open(CACHE, encoding='utf-8') as f:
            all_data = json.load(f)
    else:
        all_data = []

    done = {clean_inn(x['inn']) for x in all_data}
    todo = [inn for inn in inns if inn not in done]

    log(f'start todo={len(todo)} done={len(done)}')

    for i, inn in enumerate(tqdm(todo, desc='scrape')):
        rec = {'inn': inn, 'rows': []}
        try:
            oid = get_org_id(inn)
            if oid is not None:
                rec['org_id'] = oid
                rec['rows'] = parse_fin(get_bfo(oid))
        except Exception as e:
            rec['error'] = str(e)

        all_data.append(rec)
        time.sleep(0.7)

        if (i + 1) % 25 == 0:
            save(all_data)
            with_rows = sum(1 for x in all_data if x.get('rows'))
            log(f'checkpoint {len(all_data)} with_data={with_rows}')

    save(all_data)
    with_rows = sum(1 for x in all_data if x.get('rows'))
    log(f'done total={len(all_data)} with_data={with_rows}')


if __name__ == '__main__':
    main()
