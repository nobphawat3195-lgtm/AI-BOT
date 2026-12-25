#!/bin/bash
# encode-shop3d.sh <desktop frames> <phone frames> <out dir>: 254 frames -> 240-frame seamless loop that starts at the greeting (frame 120)
set -e
one(){ python3 - "$1" "$2" "$3" "$4" <<'P' | ffmpeg -v error -y -f rawvideo -pix_fmt rgb24 -s $2x$3 -framerate 24 -i - -c:v libx264 -preset slow -crf $5 -pix_fmt yuv420p -movflags +faststart -an "$4.mp4"
import sys; from PIL import Image
src,w,h,o=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]),sys.argv[4]
g=lambda i: Image.open(f'{src}/{i:04d}.png').convert('RGB').resize((w,h),Image.LANCZOS)
g(120).save(o+'.webp',quality=80,method=6)
for i in [*range(120,255),*range(15,120)]:
    im=g(i) if i<241 else Image.blend(g(i),g(i-240),(i-240)/15)
    sys.stdout.buffer.write(im.tobytes())
P
}
one $1 1280 720 $3/auto1-shop3d 23 & one $2 640 640 $3/auto1-shop3d-sm 24 & wait
