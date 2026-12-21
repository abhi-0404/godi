#!/bin/bash
# Renders shot 1 then shot 11, one at a time. Finished frames are skipped, so re-running resumes.
B="D:/personal/hackathons/WINTER HACKS/demo/video2/blender"
cd "$B"
echo "START shot01 $(date +%T)"
D:/Blender/blender.exe -b -P shot01.py -- "$B/shot01" 1920 24 2>&1 | grep -E "FRAME|Error|Traceback" > shot01.log
echo "END shot01 $(date +%T)"
ffmpeg -y -framerate 25 -i "$B/shot01/%04d.png" -c:v libx264 -crf 16 -pix_fmt yuv420p "$B/shot01.mp4" > ffmpeg01.log 2>&1
echo "ENCODED shot01 $(date +%T)"
echo "START shot11 $(date +%T)"
D:/Blender/blender.exe -b -P shot11.py -- "$B/shot11" 1920 24 2>&1 | grep -E "FRAME|Error|Traceback" > shot11.log
echo "END shot11 $(date +%T)"
