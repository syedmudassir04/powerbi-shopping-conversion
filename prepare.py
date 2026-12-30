"""Rebuild the dashboard table from UCI. Pass an existing ZIP to work offline."""
from pathlib import Path
from io import BytesIO
from urllib.request import urlopen
from zipfile import ZipFile
import sys
import pandas as pd
import numpy as np

URL = 'https://archive.ics.uci.edu/static/public/468/online+shoppers+purchasing+intention+dataset.zip'
records = 12330

def bands(values, edges, labels):
    # The left edge belongs to the new band.
    return pd.cut(values, [-np.inf, *edges, np.inf], labels=labels, right=False)

def transform(z):
    df = pd.read_csv(z.open('online_shoppers_intention.csv'))
    keys = ['Month','Visitor','Day type','Product pages','Traffic']
    count = 'Sessions'
    data = pd.DataFrame({
        'Month':df.Month.replace({'June':'Jun'}),
        'Visitor':df.VisitorType.map({'New_Visitor':'New','Returning_Visitor':'Returning','Other':'Other'}),
        'Day type':np.where(df.Weekend,'Weekend','Weekday'),
        'Product pages':bands(df.ProductRelated,[1,6,11,21,41,81],['0','1–5','6–10','11–20','21–40','41–80','81+']),
        'Traffic':np.where(df.TrafficType.isin([1,2,3,4,13]),'Source '+df.TrafficType.astype(str),'Other'),
        'Sessions':1, 'Purchases':df.Revenue.astype(int),
        'Seconds':df.ProductRelated_Duration, 'Pages':df.ProductRelated,
        'Exit sum':df.ExitRates
    })
    assert len(df) == records, 'Unexpected source size. Check the UCI version.'
    assert data.notna().all().all(), 'Review missing or unmatched categories.'
    grouped = data.groupby(keys, observed=True, as_index=False, sort=True).sum()
    assert grouped[count].sum() == len(data)
    return grouped.round(6)

if __name__ == '__main__':
    src = Path(sys.argv[1]).read_bytes() if len(sys.argv) > 1 else urlopen(URL, timeout=120).read()
    with ZipFile(BytesIO(src)) as archive:
        out = transform(archive)
    out.to_csv(Path(__file__).parent / 'data.csv', index=False, lineterminator='\n')
    print(f'Wrote {len(out):,} groups')
