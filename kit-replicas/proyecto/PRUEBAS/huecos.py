import sys,json,subprocess,os
v=sys.argv[1]; f=f'FINALES/REPLICA_{v}_ES.mp4'; w=f'TRABAJO/qc_{v}.wav'
subprocess.run(['ffmpeg','-v','error','-y','-i',f,'-ac','1','-ar','16000',w],check=True)
subprocess.run(['whisper-cli','-m',os.path.expanduser('~/.cache/whisper-cpp/ggml-large-v3-turbo.bin'),'-l','es','-f',w,'-ml','1','-sow','-mc','0','-oj','-of',f'TRABAJO/qc_{v}'],capture_output=True)
d=[(s['offsets']['from']/1000,s['offsets']['to']/1000) for s in json.load(open(f'TRABAJO/qc_{v}.json'))['transcription'] if s['text'].strip()]
gaps=[(round(d[i][1],1),round(d[i+1][0]-d[i][1],1)) for i in range(len(d)-1) if d[i+1][0]-d[i][1]>2.0]
print(v,'palabras',len(d),'huecos>2s',gaps); os.remove(w)
