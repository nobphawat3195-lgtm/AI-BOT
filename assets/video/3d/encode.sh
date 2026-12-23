#!/bin/bash
# encode.sh <frames dir> <out dir>
set -e; F=$1; O=$2; mkdir -p $O
X="-c:v libx264 -preset veryslow -tune film -pix_fmt yuv420p -movflags +faststart -an"
ffmpeg -v error -y -framerate 24 -i $F/%04d.png -vf scale=1280:720:flags=lanczos $X -crf 23 $O/auto1-wheel3d.mp4 &
ffmpeg -v error -y -framerate 24 -i $F/%04d.png -vf scale=854:480:flags=lanczos $X -crf 26 $O/auto1-wheel3d-sm.mp4 &
wait
python3 - $F $O <<'P'
import sys; from PIL import Image
i=Image.open(sys.argv[1]+'/0001.png').convert('RGB')
i.resize((1280,720),Image.LANCZOS).save(sys.argv[2]+'/auto1-wheel3d.webp',quality=78,method=6)
i.resize((854,480),Image.LANCZOS).save(sys.argv[2]+'/auto1-wheel3d-sm.webp',quality=74,method=6)
P
ls -la $O; ffprobe -v error -show_entries stream=codec_name,width,height,nb_frames,duration -of csv=p=0 $O/auto1-wheel3d.mp4
