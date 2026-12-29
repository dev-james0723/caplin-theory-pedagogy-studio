import tempfile
import unittest
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
import learning_store

class LearningStoreTests(unittest.TestCase):
    def test_dedupe_version_and_audio_status(self):
        with tempfile.TemporaryDirectory() as td:
            base=Path(td); store=base/'store'
            first=base/'lecture.txt'; first.write_text('sequence and model composition',encoding='utf-8')
            r1=learning_store.ingest_resource(first,'Lecture A','lecture-transcript','instructor',store_root=store)
            r1_repeat=learning_store.ingest_resource(first,'Lecture A','lecture-transcript','instructor',store_root=store)
            self.assertEqual(r1['resource_id'],r1_repeat['resource_id'])
            second=base/'lecture-v2.txt'; second.write_text('sequence, model composition, and harmonization',encoding='utf-8')
            r2=learning_store.ingest_resource(second,'Lecture A','lecture-transcript','instructor',store_root=store)
            self.assertEqual(2,r2['version'])
            self.assertEqual(2,len(list(learning_store.load_manifest(store))))
            audio=base/'lecture.m4a'; audio.write_bytes(b'not-real-audio')
            ar=learning_store.ingest_resource(audio,'Lecture Audio','recording','instructor',store_root=store)
            self.assertEqual('pending_transcription',ar['status'])
            self.assertTrue((store/'receipts'/(r1['resource_id']+'.md')).exists())

if __name__=='__main__':
    unittest.main()
