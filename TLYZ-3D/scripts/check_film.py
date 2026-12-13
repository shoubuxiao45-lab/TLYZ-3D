"""Validate decodability, constant frame timing, dimensions and audio of delivered MP4s."""
from pathlib import Path
import json, hashlib, subprocess,sys
root=Path(__file__).resolve().parents[1]
folder=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else root.parent
reports=[]
for direction,duration,w,h in [('横屏',60,3840,2160),('竖屏',36,2160,3840)]:
    fn=folder/f'铜陵一中_{direction}{duration}秒_4K.mp4'
    b=fn.read_bytes()
    ff=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-of','json',str(fn)]))
    v=next(i for i in ff['streams'] if i['codec_type']=='video')
    a=next(i for i in ff['streams'] if i['codec_type']=='audio')
    assert (v['width'],v['height'])==(w,h) and v['avg_frame_rate']=='30/1' and int(v['nb_frames'])==duration*30
    assert v['codec_name']=='h264' and a['codec_name']=='aac' and v['pix_fmt']=='yuv420p' and int(a['sample_rate'])==48000 and a['channels']==2
    assert all(abs(float(i['duration'])-duration)<.04 for i in (v,a))
    assert b.index(b'moov')<b.index(b'mdat')
    subprocess.run(['ffmpeg','-nostdin','-loglevel','error','-xerror','-threads','3','-i',str(fn),'-map','0','-f','null','-'],check=True)
    cover=folder/(direction+'封面_4K.jpg')
    subprocess.run(['ffmpeg','-nostdin','-loglevel','error','-y','-ss','2.6','-i',str(fn),'-q:v','2','-frames:v','1',str(cover)],check=True)
    stats=dict(name=fn.name,bytes=len(b),sha256=hashlib.sha256(b).hexdigest(),resolution=[w,h],fps=v['avg_frame_rate'],frames=int(v['nb_frames']),
        seconds=float(v['duration']),audio_seconds=float(a['duration']),video='H.264 '+v['profile']+' '+v['pix_fmt'],audio='AAC stereo 48 kHz',
        faststart=True,decoded_without_errors=True)
    print(stats,flush=True);reports.append(stats)
(root/'review/video.json').write_text(json.dumps(reports,ensure_ascii=False,indent=2),encoding='utf8')

