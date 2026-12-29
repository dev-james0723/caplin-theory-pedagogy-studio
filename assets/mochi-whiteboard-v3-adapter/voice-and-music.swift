import Foundation
import AVFoundation
struct Demo:Decodable { let label:String; let notes:[[Int]]; let seconds:Double }
struct Scene:Decodable { let id:String; let cues:[String]; let demo:Demo? }
guard CommandLine.arguments.count>1 else {
 FileHandle.standardError.write(Data("Usage: swift voice-and-music.swift LESSON [SCENE ...] or --doctor\n".utf8)); exit(2)
}
let requestedVoice=ProcessInfo.processInfo.environment["MOCHI_VOICE_ID"] ?? "com.apple.siri.natural.Nora"
let installedVoices=AVSpeechSynthesisVoice.speechVoices()
guard let voice=installedVoices.first(where:{$0.identifier==requestedVoice}) ?? AVSpeechSynthesisVoice(identifier:requestedVoice) else {
 FileHandle.standardError.write(Data("Required local teaching voice unavailable; do not silently substitute\n".utf8)); exit(3)
}
if requestedVoice=="com.apple.siri.natural.Nora" && voice.quality.rawValue<2 {
 FileHandle.standardError.write(Data("Nora enhanced quality not available\n".utf8)); exit(3)
}
print("Voice",voice.identifier,"quality",voice.quality.rawValue)
if CommandLine.arguments[1]=="--doctor" { exit(0) }
let root=URL(fileURLWithPath:CommandLine.arguments[1])
let scenes=try JSONDecoder().decode([Scene].self,from:Data(contentsOf:root.appendingPathComponent("lesson-data.json")))
let out=root.appendingPathComponent("audio-source")
try FileManager.default.createDirectory(at:out,withIntermediateDirectories:true)
let synth=AVSpeechSynthesizer()
func speak(_ text:String,_ dest:URL) throws {
 if FileManager.default.fileExists(atPath:dest.path) { throw NSError(domain:"MochiFreshRevisionRequired",code:1) }
 let u=AVSpeechUtterance(string:text); u.voice=voice; u.rate=0.50; u.pitchMultiplier=1.02
 let temporary=dest.deletingPathExtension().appendingPathExtension("tmp.caf")
 var file:AVAudioFile?; var done=false; var samples:AVAudioFramePosition=0; var failure:Error?
 synth.write(u){ b in
  guard let p=b as? AVAudioPCMBuffer else{return}
  if p.frameLength==0 {done=true;return}
  do {
   if file==nil {file=try AVAudioFile(forWriting:temporary,settings:p.format.settings,commonFormat:p.format.commonFormat,interleaved:p.format.isInterleaved)}
   try file?.write(from:p);samples+=AVAudioFramePosition(p.frameLength)
  } catch {failure=error;done=true}
 }
 let deadline=Date().addingTimeInterval(40)
 while !done && Date()<deadline {RunLoop.current.run(until:Date().addingTimeInterval(0.05))}
 if let e=failure {throw e}
 guard done && samples>1000 else {throw NSError(domain:"MochiSpeech",code:1)}
 file=nil
 try FileManager.default.moveItem(at:temporary,to:dest)
}
func demoAudio(_ demo:Demo,_ dest:URL) throws {
 if FileManager.default.fileExists(atPath:dest.path) { throw NSError(domain:"MochiFreshRevisionRequired",code:1) }
 let engine=AVAudioEngine();let sampler=AVAudioUnitSampler()
 engine.attach(sampler)
 let format=AVAudioFormat(standardFormatWithSampleRate:48000,channels:2)!
 engine.connect(sampler,to:engine.mainMixerNode,format:format)
 let bank=URL(fileURLWithPath:"/System/Library/Components/CoreAudio.component/Contents/Resources/gs_instruments.dls")
 try sampler.loadSoundBankInstrument(at:bank,program:0,bankMSB:UInt8(kAUSampler_DefaultMelodicBankMSB),bankLSB:UInt8(kAUSampler_DefaultBankLSB))
 try engine.enableManualRenderingMode(.offline,format:format,maximumFrameCount:4096)
 try engine.start()
 let file=try AVAudioFile(forWriting:dest,settings:format.settings)
 let buf=AVAudioPCMBuffer(pcmFormat:format,frameCapacity:4096)!
 func render(_ n:Int) throws {
  var rem=n
  while rem>0 {
   let frames=AVAudioFrameCount(min(rem,4096))
   let status=try engine.renderOffline(frames,to:buf)
   if status == .success && buf.frameLength>0 {try file.write(from:buf);rem-=Int(buf.frameLength)}
   else if status == .cannotDoInCurrentContext {continue}
   else {throw NSError(domain:"MochiPiano",code:Int(status.rawValue))}
  }
 }
 for chord in demo.notes {
  let total=Int(demo.seconds*48000); let on=Int(Double(total)*0.86)
  for n in chord {sampler.startNote(UInt8(n),withVelocity:76,onChannel:0)}
  try render(on)
  for n in chord {sampler.stopNote(UInt8(n),onChannel:0)}
  try render(total-on)
 }
 try render(24000); engine.stop()
}
let selected=CommandLine.arguments.count>2 ? Set(CommandLine.arguments.dropFirst(2)):Set(scenes.map{$0.id})
for sc in scenes where selected.contains(sc.id) {
 for (i,cue) in sc.cues.enumerated() {
  try speak(cue,out.appendingPathComponent("\(sc.id)-\(i).caf"))
 }
 if let demo=sc.demo { try demoAudio(demo,out.appendingPathComponent("\(sc.id)-music.caf")) }
 print("Audio finished",sc.id)
 fflush(stdout)
}
