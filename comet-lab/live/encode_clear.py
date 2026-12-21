from pathlib import Path
import json,subprocess,imageio_ffmpeg,cv2,numpy as np
p=Path('stills')
seq=json.loads((p/'timeline.json').read_text())
out=Path('../../outputs/SOHO-Five-Photos.mp4')
rate=20
lines=['ffconcat version 1.0']
for j,(_,ms) in enumerate(seq):
 lines.extend([f"file '{j}.png'",'option framerate 20',f'duration {ms/1000:.2f}'])
lines.append("file '10.png'")
lines.append("option framerate 20")
(p/'stills.ffconcat').write_text('\n'.join(lines)+'\n',encoding='ascii')
num=round(sum(ms for _,ms in seq)/1000*rate)
subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(),'-hide_banner','-loglevel','error','-y','-safe','0','-f','concat','-i',str(p/'stills.ffconcat'),'-vf','fps=20','-frames:v',str(num),'-c:v','libx264','-preset','fast','-threads','4','-tune','stillimage','-crf','14','-pix_fmt','yuv420p','-movflags','+faststart',str(out)],check=True)
cap=cv2.VideoCapture(str(out))
print(cap.get(cv2.CAP_PROP_FRAME_COUNT),num,cap.get(cv2.CAP_PROP_FPS),out.stat().st_size)
assert int(cap.get(cv2.CAP_PROP_FRAME_COUNT))==num
frame=0
for j,(_,ms) in enumerate(seq):
 cap.set(cv2.CAP_PROP_POS_FRAMES,frame+int(ms/100))
 ok,img=cap.read()
 assert ok and img.shape==(1000,1600,3)
 ref=cv2.imread(str(p/f'{j}.png'))
 e=np.mean(cv2.absdiff(ref,img))
 print(j,round(float(e),2))
 assert e<4.0
 frame+=int(ms/50)
cap.release()
