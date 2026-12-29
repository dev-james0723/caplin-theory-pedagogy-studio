import pathlib, json, subprocess, wave, math, sys, hashlib
P=pathlib.Path(sys.argv[1]).expanduser().resolve(); d=P/'lesson'
data=json.loads((d/'lesson-data.json').read_text()); build=P/'build/lesson/work/audio'; build.mkdir(parents=True,exist_ok=True)
rate=48000; frame=2000
def run(args):
 subprocess.run(args,check=True,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE)
def read(p):
 wav=p.with_suffix('.wav')
 run(['ffmpeg','-nostdin','-v','error','-y','-i',str(p),'-af',('highpass=f=40,volume=10dB,alimiter=limit=0.75:level=false' if '-music' in p.stem else 'highpass=f=65,volume=-2dB'),'-ar',str(rate),'-ac','1','-c:a','pcm_s16le',str(wav)])
 with wave.open(str(wav),'rb') as w: b=w.readframes(w.getnframes())
 return b
def silence(n):return b'\0\0'*n
def stamp(t):return round(t*1000)
chosen=sys.argv[2:]
for s in data:
 if chosen and s['id'] not in chosen:continue
 # integer sample clock, exact frame boundary for each beat. Separate spoken and protected music windows.
 audio=b''; starts=[]; caps=[]; windows=[]
 for i,cue in enumerate(s['cues']):
  starts.append(len(audio)//2); b=read(d/'audio-source'/f"{s['id']}-{i}.caf")
  # Natural pauses; avoid arbitrary word timing. Caption matches separately synthesized spoken phrase.
  start=len(audio)//2; audio+=b
  stop=len(audio)//2
  caps.append({'start':start/rate,'end':stop/rate,'text':s.get('displayCues',s['cues'])[i]})
  # quiet pause before next beat; all boundaries frame aligned.
  pad=round(.28*rate); audio+=silence(pad)
  extra=(-len(audio)//2)%frame; audio+=silence(extra)
  windows.append({'kind':'speech','startSample':start,'endSample':stop})
 if s.get('demo'):
  starts.append(len(audio)//2)
  # Give the whiteboard's listening marker a silent lead-in before the music.
  audio+=silence(24000)
  b=read(d/'audio-source'/f"{s['id']}-music.caf"); start=len(audio)//2
  audio+=b; stop=len(audio)//2
  caps.append({'start':start/rate,'end':stop/rate,'text':s['demo']['label']})
  windows.append({'kind':'music','startSample':start,'endSample':stop,'label':s['demo']['label']})
  audio+=silence(12000);audio+=silence((-len(audio)//2)%frame)
 duration=len(audio)/2/rate
 with wave.open(str(build/(s['id']+'.wav')),'wb') as w:w.setnchannels(1);w.setsampwidth(2);w.setframerate(rate);w.writeframes(audio)
 meta={'name':s['id'],'duration':duration,'segmentStarts':[x/rate for x in starts],'segments':s['cues']+([s['demo']['label']] if s.get('demo') else []),'exactCues':caps,'windows':windows,'durationSamples':len(audio)//2,'sampleRate':rate,'sourceVoice':'AVSpeechSynthesisVoice; exact identifier and quality recorded by voice-and-music.swift in voice log','sourcePiano':'Apple GS DLS instrument program 0, offline AVAudioUnitSampler'}
 (build/(s['id']+'.json')).write_text(json.dumps(meta,ensure_ascii=False,indent=2)); print(s['id'],duration,flush=True)
