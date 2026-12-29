#!/usr/bin/env python3
"""Local score-repertoire index and note-event alignment. No network or student-data storage."""
import argparse, hashlib, json, math, os, statistics
from pathlib import Path
from collections import defaultdict
import numpy as np
from music21 import converter, chord, note

DEFAULT_INDEX = Path(os.environ.get(
    "CAPLIN_REPERTOIRE_INDEX", "~/.local/share/caplin-form-tutor/repertoire/index.json"
)).expanduser()
SCHEMA=1

def score_entry(path, source=None):
    path=Path(path).resolve(); score=converter.parse(str(path)); parts=list(score.parts) or [score]
    grouped=defaultdict(lambda:{"p":set(),"m":set(),"b":set(),"measure":None,"beat":None})
    for pi, part in enumerate(parts):
        for n in part.flatten().notes:
            if float(n.duration.quarterLength)<=0: continue
            pitches={int(p.midi) for p in n.pitches}
            if not pitches: continue
            q=round(float(n.offset),5); g=grouped[q];g["p"].update(pitches)
            if pi==0:
                g["m"].add(max(pitches));g["measure"]=str(n.measureNumber or 0)
                try:g["beat"]=float(n.beat)
                except Exception:pass
            if pi==len(parts)-1 and len(parts)>1:g["b"].add(min(pitches))
    events=[]
    for q,g in sorted(grouped.items()):
        if not g["p"]:continue
        events.append({"q":q,"p":sorted(g["p"]),"m":sorted(g["m"]),"b":sorted(g["b"]),"measure":g["measure"],"beat":g["beat"]})
    md=score.metadata
    return {"id":hashlib.sha256(path.read_bytes()).hexdigest(),"path":str(path),"source":source or str(path),"composer":str(md.composer or "Unknown") if md else "Unknown","title":str(md.title or path.stem) if md else path.stem,"events":events}

def build_index(paths,out=DEFAULT_INDEX):
    out=Path(out); out.parent.mkdir(parents=True,exist_ok=True)
    existing={}
    if out.exists():
        old=json.loads(out.read_text())
        if old.get("schema")!=SCHEMA: raise ValueError("unsupported index schema")
        existing={e["id"]:e for e in old["entries"]}
    errors=[]
    for path, source in paths:
        try:
            p=Path(path); digest=hashlib.sha256(p.read_bytes()).hexdigest()
            if digest not in existing: existing[digest]=score_entry(p,source)
        except Exception as exc: errors.append({"path":str(path),"error":str(exc)[:180]})
    tmp=out.with_suffix(".tmp")
    tmp.write_text(json.dumps({"schema":SCHEMA,"entries":list(existing.values())},ensure_ascii=False,separators=(",",":"))); os.replace(tmp,out)
    return {"entries":len(existing),"errors":errors,"index":str(out)}

def observed_groups(notes, tolerance=.095):
    g=[]
    for n in sorted(notes,key=lambda n:float(n["start_seconds"])):
        t=float(n["start_seconds"]);p=int(n["midi_note"])
        if not g or t-g[-1]["t"]>tolerance:g.append({"t":t,"p":set()})
        g[-1]["p"].add(p)
    return g

def align_events(obs,ref):
    # Smith-Waterman with explicit gap penalties. A match requires an actual
    # pitch intersection; octave errors and arbitrary jumps never earn matches.
    N,M=len(obs),len(ref)
    if not N or not M:return {"score":0.0,"matched_onsets":0,"melody_hits":0,"bass_hits":0,"anchors":[]}
    dp=np.zeros((N+1,M+1),dtype=np.float32); back=np.zeros((N+1,M+1),dtype=np.uint8)
    # Vectorized pitch intersection matrix, preserving exact MIDI pitches.
    x=np.zeros((N,128),dtype=np.float32); y=np.zeros((M,128),dtype=np.float32)
    ym=np.zeros_like(y);yb=np.zeros_like(y)
    for i,o in enumerate(obs):
        x[i,list(o["p"])]=1
    for j,e in enumerate(ref):
        y[j,e["p"]]=1;ym[j,e["m"]]=1;yb[j,e["b"]]=1
    hits=x@y.T; mh=x@ym.T; bh=x@yb.T
    recall=hits/np.maximum(y.sum(axis=1)[None,:],1)
    precision=hits/np.maximum(x.sum(axis=1)[:,None],1)
    sim=np.where(hits>0, .75+1.55*recall+.35*precision+.65*(mh>0)+.45*(bh>0),-2.7)
    # Row recurrence with left-gap path. Each row is computed in C via
    # maximum.accumulate rather than Python nested loops.
    gap=1.35; cols=np.arange(1,M+1,dtype=np.float32); 
    for i in range(1,N+1):
        diag=dp[i-1,:M]+sim[i-1]; up=dp[i-1,1:]-gap
        base=np.maximum(0,np.maximum(diag,up))
        row=np.maximum.accumulate(base+gap*cols)-gap*cols
        dp[i,1:]=row
        back[i,1:]=np.where(row<=1e-5,0,np.where(row>base+1e-5,3,np.where(diag>=up,1,2)))
    i,j=np.unravel_index(int(dp.argmax()),dp.shape); raw=float(dp[i,j]); pairs=[]
    while i>0 and j>0 and dp[i,j]>1e-5:
        d=int(back[i,j])
        if d==1:
            if hits[i-1,j-1]>0:pairs.append((i-1,j-1))
            i-=1;j-=1
        elif d==2:i-=1
        elif d==3:j-=1
        else:break
    pairs.reverse()
    if not pairs:return {"score":0.0,"matched_onsets":0,"melody_hits":0,"bass_hits":0,"anchors":[]}
    m=len(pairs); mel=sum(bool(mh[i,j]) for i,j in pairs); bass=sum(bool(bh[i,j]) for i,j in pairs)
    span=pairs[-1][0]-pairs[0][0]+1; rspan=pairs[-1][1]-pairs[0][1]+1
    cov=m/max(N,1); local=m/max(span,rspan,1)
    pmean=float(np.mean([recall[i,j] for i,j in pairs]))
    # Score is an uncalibrated ranking statistic, not probability.
    quality=.45*cov+.30*local+.25*pmean
    strength=quality*min(1,m/20)*(.80+.20*min(1,mel/10))
    intervals=[]
    for (i,j),(k,l) in zip(pairs,pairs[1:]):
        dq=ref[l]["q"]-ref[j]["q"];dt=obs[k]["t"]-obs[i]["t"]
        if dq>0 and dt>0:intervals.append(dt/dq)
    med=statistics.median(intervals) if intervals else None
    timing=sum(.35*med<=v<=2.8*med for v in intervals)/len(intervals) if med and intervals else 0.0
    anchors=[]
    for i,j in pairs:
        e=ref[j];anchors.append({"audio_seconds":round(obs[i]["t"],3),"score_quarter_offset":e["q"],"measure":e["measure"],"beat":e["beat"],"matched_pitches":sorted(obs[i]["p"] & set(e["p"]))})
    return {"score":round(float(strength),4),"matched_onsets":m,"melody_hits":mel,"bass_hits":bass,"observed_coverage":round(cov,4),"local_coverage":round(float(local),4),"pitch_recall":round(pmean,4),"timing_consistency":round(timing,4),"median_seconds_per_quarter":round(med,4) if med else None,"anchors":anchors}

def search(notes,index=DEFAULT_INDEX,known_score=None):
    obs=observed_groups(notes); index=Path(index)
    entries=json.loads(index.read_text())["entries"] if index.exists() else []
    if known_score:
        extra=score_entry(known_score)
        if not any(e["id"]==extra["id"] for e in entries):entries=[*entries,extra]
    ranked=[]
    for e in entries:
        r=align_events(obs,e["events"])
        ranked.append({**{k:e[k] for k in ("id","path","source","composer","title")},**r})
    ranked.sort(key=lambda x:(x["score"],x["matched_onsets"]),reverse=True)
    top=ranked[0] if ranked else {}
    margin=top.get("score",0)-(ranked[1]["score"] if len(ranked)>1 else 0)
    good=(len(ranked)>=2 and top.get("matched_onsets",0)>=12 and top.get("melody_hits",0)>=8 and top.get("bass_hits",0)>=3 and top.get("observed_coverage",0)>=.55 and top.get("local_coverage",0)>=.50 and top.get("timing_consistency",0)>=.60 and margin>=.08)
    return {"method":"exact_midi_onset_sequence_alignment_v1","catalogue_size":len(entries),"observed_onsets":len(obs),"status":"probable" if good else "unresolved","margin":round(margin,4),"selected":top if good else None,"candidates":ranked[:5],"score_verified":False,"thresholds_are_calibrated":False}

def main():
    p=argparse.ArgumentParser(); sub=p.add_subparsers(dest="cmd",required=True)
    b=sub.add_parser("index");b.add_argument("--index",type=Path,default=DEFAULT_INDEX);b.add_argument("scores",nargs="+",type=Path)
    s=sub.add_parser("search");s.add_argument("--index",type=Path,default=DEFAULT_INDEX);s.add_argument("--notes",type=Path,required=True,nargs="+");s.add_argument("--known-score",type=Path);s.add_argument("--output",type=Path)
    a=p.parse_args()
    if a.cmd=="index":res=build_index([(v,None) for v in a.scores],a.index)
    else:
        res=search([n for p in a.notes for n in json.loads(p.read_text())],a.index,a.known_score)
        if a.output:a.output.write_text(json.dumps(res,ensure_ascii=False,indent=2))
    print(json.dumps(res,ensure_ascii=False))
if __name__=="__main__":main()

