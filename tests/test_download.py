from datetime import datetime, timezone
import contextlib
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

spec=importlib.util.spec_from_file_location('admin',Path(__file__).resolve().parents[1]/'scripts/admin.py')
admin=importlib.util.module_from_spec(spec)
spec.loader.exec_module(admin)

class DownloadTests(unittest.TestCase):
 def row(self, number, raw=b'local-test-audio'):
  ident=f'00000000-0000-0000-0000-{number:012d}'
  return dict(id=ident, metadata={'session':'test-session'},sha256=hashlib.sha256(raw).hexdigest(),object_path=ident+'.wav',received_at=datetime.now(timezone.utc).isoformat())
 def run_download(self,folder,rows,raw=b'local-test-audio',page_size=None):
  calls=[]
  def response(req,timeout):
   self.assertEqual(req.get_method(),'GET')
   url=req.full_url;calls.append(url)
   if '/rest/' in url:
    selected=rows
    if '&id=gt.' in url:selected=[r for r in rows if r['id']>url.split('&id=gt.')[1]]
    data=json.dumps(selected[:500]).encode()
   else:data=raw
   return io.BytesIO(data)
  with patch.dict(os.environ,{'SUPABASE_URL':'https://test.supabase.co','SUPABASE_SERVICE_ROLE_KEY':'unit-test-only'}),patch.object(sys,'argv',['admin','download',str(folder)]),patch.object(admin.urllib.request,'urlopen',side_effect=response),contextlib.redirect_stdout(io.StringIO()):admin.main()
  return calls
 def test_incremental_and_new_recording(self):
  with tempfile.TemporaryDirectory() as directory:
   folder=Path(directory);self.run_download(folder,[self.row(1)])
   calls=self.run_download(folder,[self.row(1),self.row(2)])
   objects=[c for c in calls if '/storage/' in c]
   self.assertEqual(len(objects),1);self.assertTrue(objects[0].endswith(self.row(2)['object_path']))
   self.assertEqual(len(json.loads((folder/'manifest.json').read_text())),2)
 def test_wrong_hash_preserves_previous_manifest(self):
  with tempfile.TemporaryDirectory() as directory:
   folder=Path(directory);self.run_download(folder,[self.row(1)])
   before=(folder/'manifest.json').read_bytes()
   with self.assertRaises(SystemExit):self.run_download(folder,[self.row(1),self.row(2)],raw=b'corrupt')
   self.assertEqual((folder/'manifest.json').read_bytes(),before)
   self.assertFalse((folder/'audio'/self.row(2)['object_path']).exists())
 def test_withdrawn_is_not_downloaded(self):
  with tempfile.TemporaryDirectory() as directory:
   folder=Path(directory)
   (folder/'withdrawn.json').write_text('["test-session"]')
   calls=self.run_download(folder,[self.row(1)])
   self.assertFalse(any('/storage/' in url for url in calls))
   self.assertEqual(json.loads((folder/'manifest.json').read_text()),[])
 def test_expired_is_not_downloaded(self):
  with tempfile.TemporaryDirectory() as directory:
   folder=Path(directory);row=self.row(1);row['received_at']='2000-01-01T00:00:00Z'
   calls=self.run_download(folder,[row])
   self.assertFalse(any('/storage/' in url for url in calls))
   self.assertEqual(json.loads((folder/'expired.json').read_text()),[row['id']])
 def test_review(self):
  with tempfile.TemporaryDirectory() as directory:
   folder=Path(directory);row=self.row(1);row['metadata']['age']=17
   self.run_download(folder,[row])
   self.assertTrue((folder/'review'/'audio'/row['object_path']).is_file())
   self.assertFalse((folder/'audio'/row['object_path']).exists())
   self.assertEqual(json.loads((folder/'bank.json').read_text())['eligible'],[])
 def test_keyset_pagination(self):
  with tempfile.TemporaryDirectory() as directory:
   rows=[self.row(i) for i in range(501)];calls=self.run_download(Path(directory),rows)
   pages=[c for c in calls if '/rest/' in c]
   self.assertEqual(len(pages),2);self.assertIn('&id=gt.'+rows[499]['id'],pages[1])
   self.assertEqual(len(json.loads((Path(directory)/'manifest.json').read_text())),501)
if __name__=='__main__':unittest.main()
