#!/bin/sh
# The upload file from tools/record_video.py's master: build/video/desert-dream-4k.mp4.  H.265 (x265, 8-bit 4:2:0, BT.709),
# 50 frames a second, 4:3 at 2880 x 2160.  The machine's frame (768 x 272: 48 us of a line, 272 lines) is shown in its true shape:
# a 4:3 PAL picture is 52 us x 288 lines, so the frame is (48/52 x 4) : (272/288 x 3) = 1.30 : 1.  Lines x 8 (whole: 2176, a
# CPC line cut at the top and the bottom, in the border, to 2160), pixels x 4 by nearest then to 2836 (3.69 each), centred in
# 2880 x 2160 with black at the sides.  The sound AAC 384 kb/s, 48 kHz.
# The machine's frame is 312 x 64 us (50.08 Hz), so its sound has 880 samples a frame, not 882: the sound is stretched to the
# frames' length (0.16%, under 3 cents) so that picture and sound stay together at exactly 50 frames a second.
# The last 3 s fade to black and silence.  2160 lines keep the dots sharp through 4:2:0 and YouTube's own encode.
#   tools/encode_video.sh              (CRF, PRESET: x265's, 16 and slow)
set -e
cd "$(dirname "$0")/.."
D=${OUTDIR:-build/video}
N=$(sed -n 's/^frames //p' "$D/frames.txt")
T=$(awk "BEGIN{print $N/50}")
F=$(awk "BEGIN{print $N/50-3}")
S=$(ffprobe -v error -select_streams a -show_entries stream=duration_ts -of csv=p=0 "$D/sound.wav")
R=$(awk "BEGIN{printf \"%d\", $S*50/$N + 0.5}")
echo "$N frames, $S samples: the sound at $R Hz"
ffmpeg -hide_banner -loglevel warning -stats -y -i "$D/master.mkv" -i "$D/sound.wav" \
  -filter_complex "[0:v]scale=3072:2176:flags=neighbor,scale=2836:2176:flags=lanczos,crop=2836:2160,pad=2880:2160:22:0:black,setsar=1,fade=t=out:st=$F:d=3,scale=out_color_matrix=bt709:out_range=tv,format=yuv420p[v];[1:a]asetrate=$R,aresample=48000:resampler=soxr,atrim=0:$T,afade=t=out:st=$F:d=3[a]" \
  -map "[v]" -map "[a]" \
  -c:v libx265 -preset "${PRESET:-slow}" -crf "${CRF:-16}" -tag:v hvc1 \
  -x265-params "keyint=50:min-keyint=25:open-gop=0:bframes=3:aq-mode=3:log-level=error" \
  -colorspace bt709 -color_primaries bt709 -color_trc bt709 -color_range tv \
  -c:a aac -b:a 384k -ar 48000 -movflags +faststart -r 50 "$D/desert-dream-4k.mp4"
ffprobe -v error -show_entries stream=codec_name,width,height,r_frame_rate,duration -of compact "$D/desert-dream-4k.mp4"
