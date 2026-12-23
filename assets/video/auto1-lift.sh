# cut.sh W H OUT CRF x1 x2 x3 x4 : car on the lift > inspection > mechanic walks in > car goes up > (loop)
# 8987070c.mp4 = 8987070 from 0:00.4 with the wall signs (text, car make) blurred
W=$1;H=$2;O=$3;CRF=$4; shift 4
g="fps=25,setsar=1,format=gbrp"; T=0.6
c(){ echo "scale=$W:$H:force_original_aspect_ratio=increase:flags=lanczos,crop=$W:$H:(iw-ow)*$1:(ih-oh)/2"; }
bright="eq=contrast=1.08:brightness=-0.16:saturation=.75:gamma=.82,colorbalance=rs=-.10:bs=.14:rm=-.07:bm=.10:rh=-.04:bh=.05"
dark="eq=contrast=1.05:brightness=0.03:saturation=.95:gamma=1.45,colorbalance=rs=-.05:bs=.10:bm=.05"
mid="eq=contrast=1.04:gamma=1.12:saturation=.9,colorbalance=bs=.06:bm=.03"
ffmpeg -v error -y -t 3.6 -i 8987070c.mp4 -ss 8 -t 3.6 -i 4489809h.mp4 -ss 1.35 -t 3.6 -i 20693188h.mp4 -ss 4 -t 7.2 -i mx.mp4 -t 3.6 -i 8987070c.mp4 -filter_complex "
[0]$(c $1),$bright,$g,trim=start=$T,setpts=PTS-STARTPTS[a];
[1]$(c $2),$mid,$g[b];
[2]$(c $3),$bright,$g[c];
[3]setpts=PTS/2,$(c $4),$dark,$g[d];
[4]$(c $1),$bright,$g,trim=end=$T,setpts=PTS-STARTPTS[e];
[a][b]xfade=duration=$T:offset=2.4[ab];
[ab][c]xfade=duration=$T:offset=5.4[abc];
[abc][d]xfade=duration=$T:offset=8.4[abcd];
[abcd][e]xfade=duration=$T:offset=11.4,format=yuv420p[v]" -map "[v]" -an -t 12 -c:v libx264 -preset slow -crf $CRF -movflags +faststart $O
