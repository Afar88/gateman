#!/usr/bin/env python3
"""Assemble scenes + narration + ambient pad into the final film."""
import json, os, subprocess, sys

here = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(here, 'frames')
AUD = os.path.join(here, 'audio')
BLD = os.path.join(here, 'build')
os.makedirs(BLD, exist_ok=True)
man = json.load(open(f'{BLD}/manifest.json'))
FPS = man['fps']

def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        print('FAIL:', ' '.join(cmd)[:120]); print(r.stderr[-400:]); sys.exit(1)

# 1) encode each scene (silent video)
scene_files = []
for name, dur in man['segments']:
    out = f'{BLD}/{name}.mp4'
    run(['ffmpeg', '-y', '-framerate', str(FPS), '-i', f'{OUT}/{name}/f%05d.jpg',
         '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '19', '-t', str(dur), out])
    scene_files.append((name, dur, out))

# 2) concat videos
lst = '\n'.join(f"file '{f}'" for _, _, f in scene_files)
open(f'{BLD}/concat.txt', 'w').write(lst)
run(['ffmpeg', '-y', '-f', 'concat', '-safe', '0', '-i', f'{BLD}/concat.txt',
     '-c', 'copy', f'{BLD}/video-only.mp4'])

# 3) build audio: narration padded to scene durations, product voice inside s5
narr_map = {'s1': 'narr-S1.mp3', 's2': 'narr-S2.mp3', 's3': 'narr-S3.mp3', 's4': 'narr-S4.mp3',
            's5': 'narr-S5.mp3', 's6': 'narr-S6.mp3', 's7': 'narr-S7.mp3'}
parts = []
for name, dur in man['segments']:
    src = f'{AUD}/{narr_map[name]}'
    out = f'{BLD}/aud-{name}.wav'
    if name == 's5':
        # narration at 0, product voice delayed 8.6s, padded to dur
        run(['ffmpeg', '-y', '-i', src, '-i', f'{AUD}/prodline.mp3',
             '-filter_complex',
             f'[0:a]aformat=sample_rates=44100:channel_layouts=stereo[n];'
             f'[1:a]aformat=sample_rates=44100:channel_layouts=stereo,adelay=8600|8600,volume=1.15[p];'
             f'[n][p]amix=inputs=2:normalize=0,apad=whole_dur={dur}[a]',
             '-map', '[a]', '-t', str(dur), out])
    else:
        run(['ffmpeg', '-y', '-i', src,
             '-af', f'aformat=sample_rates=44100:channel_layouts=stereo,apad=whole_dur={dur}',
             '-t', str(dur), out])
    parts.append(out)

# concat audio parts
lst = '\n'.join(f"file '{p}'" for p in parts)
open(f'{BLD}/aconcat.txt', 'w').write(lst)
run(['ffmpeg', '-y', '-f', 'concat', '-safe', '0', '-i', f'{BLD}/aconcat.txt',
     '-c', 'copy', f'{BLD}/narration.wav'])

total = sum(d for _, d in man['segments'])
# 4) ambient pad: warm low drone, very quiet, fade in/out
run(['ffmpeg', '-y',
     '-f', 'lavfi', '-i', 'sine=frequency=98:duration=' + str(total),
     '-f', 'lavfi', '-i', 'sine=frequency=147:duration=' + str(total),
     '-f', 'lavfi', '-i', 'sine=frequency=196.5:duration=' + str(total),
     '-filter_complex',
     '[0:a][1:a][2:a]amix=inputs=3:normalize=1,volume=0.05,lowpass=f=400,'
     f'afade=t=in:st=0:d=3,afade=t=out:st={total-3}:d=3[a]',
     '-map', '[a]', f'{BLD}/pad.wav'])

# 5) mix narration + pad
run(['ffmpeg', '-y', '-i', f'{BLD}/narration.wav', '-i', f'{BLD}/pad.wav',
     '-filter_complex', '[0:a][1:a]amix=inputs=2:normalize=0[a]',
     '-map', '[a]', f'{BLD}/mix.wav'])

# 6) final mux
final = f'{here}/gateman-demo.mp4'
run(['ffmpeg', '-y', '-i', f'{BLD}/video-only.mp4', '-i', f'{BLD}/mix.wav',
     '-c:v', 'copy', '-c:a', 'aac', '-b:a', '160k', '-shortest', final])
r = subprocess.run(['ffprobe', '-v', 'quiet', '-show_entries', 'format=duration,size',
                    '-of', 'json', final], capture_output=True, text=True)
print('FINAL:', r.stdout.strip().replace('\n', ' '))
