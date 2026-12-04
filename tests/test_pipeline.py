from src.pipeline import generate, run
import duckdb

def test_pipeline(tmp_path):
    generate(tmp_path); report=run(tmp_path)
    assert report['input_rows']==1001
    assert report['accepted_rows']==996
    assert report['rejected_rows']==5
    assert run(tmp_path)==report
    with duckdb.connect(str(tmp_path/'data/gold/healthcare.duckdb')) as db:
        assert db.execute('SELECT count(*)=count(DISTINCT claim_id) FROM fact_claims').fetchone()[0]
        assert db.execute('SELECT sum(claims) FROM mart_status').fetchone()[0]==996
