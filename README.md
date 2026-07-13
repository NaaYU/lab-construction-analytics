# lab-construction-analytics

Лабораторная: анализ отрасли строительства (ОКВЭД 41.20) по реестру МСП и bo.nalog.gov.ru

## Что внутри

- `notebooks/lab.ipynb` - основной блокнот с графиками и выводами
- `data/raw/reestr.xlsx` - реестр ФНС
- `data/scraped/finance.json` - спарсенная отчётность с bo.nalog.gov.ru
- `scrape.py` - скрипт парсинга (если нужно перезапустить)

## Запуск

```bash
pip install -r requirements.txt
jupyter notebook notebooks/lab.ipynb
```

Парсинг отдельно (долго, ~30 мин на 2000 компаний):

```bash
python scrape.py
```

## GitHub

```bash
git remote add origin https://github.com/NaaYU/lab-construction-analytics.git
git push -u origin dev
```

## Дополнительно
Также импользовал cursor agent для автоматизации Git: группировка уже внесенных изменений, выполнение стандартных add/commit, дабы не делать все вручную через терминал.
