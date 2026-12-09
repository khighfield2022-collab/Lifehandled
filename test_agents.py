import re, json, unittest
from pathlib import Path
import operations
class Agents(unittest.TestCase):
 def test_roster_matches_both_interfaces(self):
  import server
  names=set()
  for path in ('index.html','public-demo/index.html'):
   s=Path(path).read_text();rows=json.loads(re.search(r'const agents=(\[.*?\]);\n',s).group(1));keys={r[0] for r in rows}
   self.assertEqual(len(rows),25);self.assertEqual(len(keys),25);self.assertTrue(keys<=set(server.AGENTS));self.assertIn('id="routeText"',s)
   if names:self.assertEqual(names,keys)
   names=keys
  self.assertEqual(len(operations.AGENTS),25);self.assertFalse(names & {k.lower() for k in operations.AGENTS})
 def test_old_cache_migrated(self):
  import sqlite3,tempfile
  from datetime import datetime
  from zoneinfo import ZoneInfo
  with tempfile.TemporaryDirectory() as d:
   def db():
    c=sqlite3.connect(d+'/ops.db');c.row_factory=sqlite3.Row;return c
   with db() as c:
    c.execute('CREATE TABLE users(plan TEXT,usage INTEGER,month TEXT)');operations.init(c)
    c.execute('INSERT INTO ops_runs VALUES(?,?,?)',(datetime.now(ZoneInfo('America/Detroit')).date().isoformat(),0,json.dumps({'agents':[{'name':'OLD'}]})))
   report=operations.run_daily(db,'2026-12',{})
   self.assertEqual(len(report['agents']),25)
