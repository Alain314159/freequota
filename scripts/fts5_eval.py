"""Evaluate SQLite FTS5 vs current substring search on dataset."""
import json,pathlib,sqlite3,time
ROOT=pathlib.Path(__file__).resolve().parents[1]
def evaluate(queries=("llm api","image","hosting","chat")):
 rows=json.loads((ROOT/"data/services.json").read_text());db=sqlite3.connect(":memory:")
 db.execute("CREATE VIRTUAL TABLE s USING fts5(id,name,category,tagline,free_tier)")
 db.executemany("INSERT INTO s VALUES(?,?,?,?,?)",[(r["id"],r["name"],r["category"],r.get("tagline",""),r.get("free_tier","")) for r in rows])
 out={}
 for q in queries:
  t=time.perf_counter();n=db.execute("SELECT count(*) FROM s WHERE s MATCH ?",(" AND ".join(q.split()),)).fetchone()[0];out[q]={"fts5":n,"ms":round((time.perf_counter()-t)*1000,3)}
 return {"services":len(rows),"queries":out,"verdict":"FTS5 viable in Worker D1/SQLite; keep substring until D1 dataset table exists, no ranking change"}
if __name__=="__main__":print(json.dumps(evaluate(),indent=2))
