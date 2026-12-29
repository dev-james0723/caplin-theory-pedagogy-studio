#!/usr/bin/env python3
from __future__ import annotations
import argparse
import json
import intelligence_store as intel

def record_transcript_score_link(store_root,source_id,lecture_title,locator,text,course_date=None,concepts=(),methods=(),composer=None,work=None,movement=None,measure_start=None,measure_end=None,mapping_status='unresolved',confidence=None,speaker=None):
    conn=intel.open_store(store_root)
    intel.import_manifest(conn,store_root)
    lecture_id=intel.get_or_create_lecture(conn,lecture_title,source_id,course_date)
    segment_id=intel.create_lecture_segment(conn,lecture_id,locator,text=text,speaker=speaker,verification='transcript')
    passage_id=None
    if composer and work and mapping_status in {'verified','probable'}:
        piece_id=intel.get_or_create_piece(conn,composer,work,movement)
        passage_id=intel.create_passage(conn,piece_id,measure_start,measure_end,note=f'transcript mapping: {mapping_status}')
    concept_ids=[intel.get_or_create_concept(conn,c) for c in concepts]
    method_ids=[intel.get_or_create_method(conn,m) for m in methods]
    claim_id=intel.link_claim(conn,text,source_id=source_id,lecture_segment_id=segment_id,passage_id=passage_id,authority='instructor',verification=mapping_status,confidence=confidence,locator=locator,concept_ids=concept_ids,method_ids=method_ids)
    conn.close()
    return {'lecture_id':lecture_id,'segment_id':segment_id,'passage_id':passage_id,'claim_id':claim_id,'mapping_status':mapping_status}

def main():
    p=argparse.ArgumentParser(description='Record a lecture segment and its evidence-based score mapping.')
    p.add_argument('--store'); p.add_argument('--source-id',required=True); p.add_argument('--lecture-title',required=True); p.add_argument('--course-date'); p.add_argument('--locator',required=True); p.add_argument('--text',required=True)
    p.add_argument('--concept',action='append',default=[]); p.add_argument('--method',action='append',default=[])
    p.add_argument('--composer'); p.add_argument('--work'); p.add_argument('--movement'); p.add_argument('--measure-start',type=int); p.add_argument('--measure-end',type=int)
    p.add_argument('--mapping-status',choices=['verified','probable','unresolved'],default='unresolved'); p.add_argument('--confidence',type=float); p.add_argument('--speaker')
    a=p.parse_args()
    print(json.dumps(record_transcript_score_link(a.store,a.source_id,a.lecture_title,a.locator,a.text,a.course_date,a.concept,a.method,a.composer,a.work,a.movement,a.measure_start,a.measure_end,a.mapping_status,a.confidence,a.speaker),ensure_ascii=False,indent=2))
    return 0

if __name__=='__main__':
    raise SystemExit(main())
