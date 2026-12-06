#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Plays the host build (tests/host/build.sh) through a script, as Q2 Pod would drive it:

    python3 tests/host/play.py BUILD_DIR DATA_DIR SCRIPT OUT_DIR

The player runs with tests/host/fbshim.c as its panel, every FB_DUMP_EVERY-th (default 3)
shown frame going to OUT_DIR as fbNNNNN.ppm (and .png). SCRIPT's lines are "SECONDS DATAGRAM",
sent to /tmp/q2-pokemini.input.sock at that time from start ("k d 218" Centre down, "t d X Y" a
touch, "w -40" the wheel); "SECONDS quit" sends SIGTERM. Card game codes: Return 170,
Play/Pause 171, Previous 222, Next 223, Centre 218."""
import glob, os, signal, socket, subprocess, sys, time
from PIL import Image

build, data, script, out = sys.argv[1:5]
os.makedirs(out, exist_ok=True)
for f in glob.glob(os.path.join(out, 'fb*')):
    os.remove(f)
env = dict(os.environ, LD_PRELOAD=os.path.join(build, 'fbshim.so'), FB_DUMP=out,
           FB_DUMP_EVERY=os.environ.get('FB_DUMP_EVERY', '3'), Q2_POKEMINI_DATA_DIR=data)
proc = subprocess.Popen([os.path.join(build, 'q2-pokemini')], env=env)
start = time.time()
sock = socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM)
for line in open(script):
    if not line.strip() or line.startswith('#'):
        continue
    at, msg = line.split(None, 1)
    while time.time() - start < float(at):
        time.sleep(0.005)
    msg = msg.strip()
    if msg == 'quit':
        proc.send_signal(signal.SIGTERM)
        break
    try:
        sock.sendto(msg.encode(), '/tmp/q2-pokemini.input.sock')
    except OSError as e:
        print('send failed:', e)
proc.wait(timeout=20)
for f in sorted(glob.glob(os.path.join(out, 'fb*.ppm'))):
    Image.open(f).save(f[:-4] + '.png')
    os.remove(f)
print('exit', proc.returncode, len(glob.glob(os.path.join(out, '*.png'))), 'frames')
