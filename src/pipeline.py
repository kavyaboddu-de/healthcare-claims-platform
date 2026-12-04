from pathlib import Path
import json, logging, random
import pandas as pd
import duckdb
ROOT = Path(__file__).resolve().parents[1]

def generate(root=ROOT, n=1000):
    rng = random.Random(42)
    raw = root / 'data/bronze'; raw.mkdir(parents=True, exist_ok=True)
    patients = pd.DataFrame({'patient_id': [f'P{i:04}' for i in range(100)]})
    providers = pd.DataFrame({'provider_id': [f'H{i:02}' for i in range(10)], 'provider_name': [f'Demo Hospital {i}' for i in range(10)]})
    rows = []
    for i in range(n):
        billed = rng.randint(100, 10000); status = rng.choice(['Paid','Paid','Denied','Pending'])
        rows.append(dict(claim_id=f'C{i:05}', patient_id=rng.choice(patients.patient_id.tolist()), provider_id=rng.choice(providers.provider_id.tolist()), claim_date=f'2026-01-{rng.randint(1,28):02}', billed=billed, paid=round(billed*.8,2) if status=='Paid' else 0, status=status, denial_reason=rng.choice(['Eligibility','Coding','Authorization']) if status=='Denied' else ''))
    claims = pd.DataFrame(rows)
    claims.loc[0,'patient_id']=''; claims.loc[1,'billed']=-100; claims.loc[2,'provider_id']='UNKNOWN'; claims.loc[3,'status']='Invalid'
    claims = pd.concat([claims,claims.iloc[[4]]],ignore_index=True)
    for name, frame in [('claims',claims),('patients',patients),('providers',providers)]: frame.to_csv(raw/f'{name}.csv',index=False)

def validate(c,p,h):
    c=c.copy(); reasons=pd.Series('',index=c.index,dtype='object')
    checks=[(c.claim_id.isna() | c.claim_id.duplicated(keep='first'),'invalid_or_duplicate_claim'),(~c.patient_id.isin(p.patient_id),'invalid_patient'),(~c.provider_id.isin(h.provider_id),'invalid_provider'),(~c.status.isin(['Paid','Denied','Pending']),'invalid_status'),(c.billed.isna() | c.paid.isna() | (c.billed<=0) | (c.paid<0) | (c.paid>c.billed),'invalid_amount'),((c.status!='Paid') & (c.paid!=0),'invalid_payment_status'),(pd.to_datetime(c.claim_date,errors='coerce').isna(),'invalid_date'),((c.status=='Denied') & c.denial_reason.fillna('').eq(''),'missing_denial_reason')]
    for mask,reason in checks: reasons.loc[mask] += reason+';'
    bad=c.loc[reasons.ne('')].assign(rejection_reason=reasons[reasons.ne('')]); good=c.loc[reasons.eq('')].copy()
    return good,bad

def run(root=ROOT):
    raw=root/'data/bronze'; silver=root/'data/silver'; gold=root/'data/gold'; quarantine=root/'data/quarantine'; reports=root/'reports'
    for d in [silver,gold,quarantine,reports]: d.mkdir(parents=True,exist_ok=True)
    c,p,h=[pd.read_csv(raw/f'{name}.csv') for name in ['claims','patients','providers']]
    good,bad=validate(c,p,h); good.to_parquet(silver/'claims.parquet',index=False); bad.to_csv(quarantine/'rejected_claims.csv',index=False)
    with duckdb.connect(str(gold/'healthcare.duckdb')) as db:
        db.register('good',good); db.register('patients',p); db.register('providers',h)
        db.execute('CREATE OR REPLACE TABLE fact_claims AS SELECT * FROM good'); db.execute('CREATE OR REPLACE TABLE dim_patient AS SELECT * FROM patients'); db.execute('CREATE OR REPLACE TABLE dim_provider AS SELECT * FROM providers')
        db.execute('''CREATE OR REPLACE TABLE mart_provider AS SELECT h.provider_name, count(*) claims, sum(c.billed) billed, sum(c.paid) paid, round(100.0*count(*) FILTER (WHERE status='Denied')/count(*),2) denial_rate FROM fact_claims c JOIN dim_provider h USING(provider_id) GROUP BY h.provider_name''')
        db.execute('''CREATE OR REPLACE TABLE mart_status AS SELECT status,count(*) claims,sum(billed) billed,sum(paid) paid FROM fact_claims GROUP BY status''')
        db.execute('''CREATE OR REPLACE TABLE mart_denials AS SELECT denial_reason,count(*) claims,sum(billed) billed FROM fact_claims WHERE status='Denied' GROUP BY denial_reason''')
        for table in ['mart_provider','mart_status','mart_denials']: db.table(table).df().to_csv(gold/f'{table}.csv',index=False)
    report={'pipeline':'healthcare','status':'success','input_rows':len(c),'accepted_rows':len(good),'rejected_rows':len(bad),'rejection_rate':len(bad)/len(c) if len(c) else 0}
    assert len(c)==len(good)+len(bad)
    (reports/'quality.json').write_text(json.dumps(report,indent=2)); logging.info('%s',report); return report

if __name__=='__main__':
    logging.basicConfig(level=logging.INFO)
    generate(); run()
