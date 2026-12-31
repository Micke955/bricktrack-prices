#!/usr/bin/env python3
"""Create a credential-free BrickOwl snapshot. Standard library only."""
import argparse,csv,datetime,decimal,io,json,os,re,sys,urllib.request,urllib.error
from pathlib import Path
D=decimal.Decimal
PRICE_URL='https://api.brickowl.com/v1/catalog/price_history_bulk?type=set'
IDS_URL='https://api.brickowl.com/v1/catalog/id_list?type=Set&id_type=set_number'
FX_URL='https://api.frankfurter.dev/v2/providers/ecb/rate/gbp/eur'
ID=re.compile(r'^[A-Za-z0-9][A-Za-z0-9._-]{0,79}$');BOID=re.compile(r'^\d+(?:-\d+)?$')

def get(url,key=None):
    headers={'User-Agent':'BrickTrackSharedFeed/1.0','Accept':'application/json,text/csv'}
    if key:
        if not url.startswith('https://api.brickowl.com/v1/catalog/'):raise ValueError('Refused key destination')
        headers['Authorization']='Bearer '+key
    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self,*a):raise ValueError('Redirect refused')
    try:
        with urllib.request.build_opener(NoRedirect()).open(urllib.request.Request(url,headers=headers),timeout=60) as response:
            body=response.read(55_000_001)
    except urllib.error.HTTPError as error:raise ValueError('Provider returned HTTP '+str(error.code)) from None
    if len(body)>55_000_000:raise ValueError('Response too large')
    if key and key.encode() in body:raise ValueError('Sensitive response refused')
    return body.decode('utf-8-sig')

def price(value):
    if value in ('',None):return None
    if not isinstance(value,str) or not re.fullmatch(r'\d+(?:\.\d{1,8})?',value):raise ValueError('Invalid price')
    n=D(value)
    if n>D('10000000'):raise ValueError('Price outside limits')
    return value if n>0 else None

def build(catalog,mapping,prices_text,fx,now):
    rows=csv.DictReader(io.StringIO(prices_text));required={'boid','6months_qty_average_new','6months_qty_average_used'}
    if not required.issubset(rows.fieldnames or []):raise ValueError('Price CSV schema changed')
    source={}
    for r in rows:
        b=r['boid']
        if not BOID.fullmatch(b) or b in source:raise ValueError('Duplicate or invalid BOID')
        source[b]=[price(r['6months_qty_average_new']),price(r['6months_qty_average_used'])]
    if not isinstance(mapping.get('boids'),dict):raise ValueError('ID schema changed')
    ids={}
    for boid,refs in mapping['boids'].items():
        if not BOID.fullmatch(boid) or not isinstance(refs,list):raise ValueError('Invalid mapping')
        for s in refs:
            if s in catalog:ids.setdefault(s,set()).add(boid)
    day=datetime.date.fromisoformat(fx['date']);age=(now.date()-day).days
    if fx['base']!='GBP' or fx['quote']!='EUR' or not 0<=age<=8 or isinstance(fx['rate'],bool) or not .1<=float(fx['rate'])<=10:raise ValueError('Invalid or stale FX rate')
    records={};ambiguous=0
    for s,boids in sorted(ids.items()):
        if len(boids)!=1:ambiguous+=1;continue
        b=next(iter(boids))
        if b in source:records[s]=[b,*source[b]]
    if not records:raise ValueError('No matched prices')
    return {'schema':1,'source':'BrickOwl','method':'6months_qty_average','currency':'GBP',
            'generated_at':now.isoformat(timespec='seconds').replace('+00:00','Z'),
            'fx':{k:fx[k] for k in ['date','base','quote','rate']},'records':records,
            'coverage':{'catalog':len(catalog),'mapped':len(records),'ambiguous_excluded':ambiguous,
            'new':sum(r[1] is not None for r in records.values()),'used':sum(r[2] is not None for r in records.values())},
            'attribution':{'name':'Brick Owl','url':'https://www.brickowl.com'}}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--catalog',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--fixture-dir',type=Path);args=p.parse_args()
    key=os.environ.get('BRICKOWL_API_KEY','').strip()
    if args.fixture_dir:
        raw=lambda name:(args.fixture_dir/name).read_text()
        prices=raw('prices.raw');mapping=json.loads(raw('ids.raw'));fx=json.loads(raw('fx.json'))
    else:
        if not re.fullmatch(r'[A-Za-z0-9]{20,200}',key):raise ValueError('BRICKOWL_API_KEY is missing or invalid')
        prices=get(PRICE_URL,key);mapping=json.loads(get(IDS_URL,key));fx=json.loads(get(FX_URL))
    catalog={r['s'] for r in json.loads(args.catalog.read_text())}
    if any(not ID.fullmatch(s) for s in catalog):raise ValueError('Invalid catalogue')
    data=build(catalog,mapping,prices,fx,datetime.datetime.now(datetime.timezone.utc))
    output=json.dumps(data,ensure_ascii=False,separators=(',',':'),allow_nan=False)
    if key and key in output:raise ValueError('Credential detected in output')
    # Refuse a sudden loss of coverage rather than publish a truncated provider response.
    if args.output.exists():
        previous=json.loads(args.output.read_text())
        if len(data['records'])<len(previous.get('records',{}))*.8:raise ValueError('Coverage dropped by more than 20%; previous snapshot retained')
    args.output.parent.mkdir(parents=True,exist_ok=True);temp=args.output.with_suffix('.tmp');temp.write_text(output);temp.replace(args.output)
    print(json.dumps(data['coverage']))

if __name__=='__main__':
    try:main()
    except Exception as e:
        # Never log provider response bodies, URLs containing credentials or raw exception messages.
        print('Snapshot generation failed ('+type(e).__name__+'). Previous published file was not replaced.',file=sys.stderr);sys.exit(1)
