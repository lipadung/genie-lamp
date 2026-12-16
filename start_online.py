#!/usr/bin/env python3
"""인터넷 어디서나 접속: 중계 서버 + localhost.run 터널 + QR (macOS)

    python3 start_online.py       # 끄려면 Control + C

주의: 화면에 나온 주소를 아는 사람은 누구나 접속해 조명을 조작할 수 있습니다. 시연할 때만 켜세요.
"""
import argparse, re, socket, subprocess, sys, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
QR = HERE / 'genie-lamp-online-qr.png'

parser = argparse.ArgumentParser()
parser.add_argument('--http', type=int, default=8000)
parser.add_argument('--serial')
parser.add_argument('--no-open', action='store_true', help='QR 이미지를 자동으로 열지 않습니다')
args = parser.parse_args()

with socket.socket() as probe:
    if probe.connect_ex(('127.0.0.1', args.http)) == 0:
        raise SystemExit(f'{args.http}번 포트가 사용 중입니다. 켜져 있는 start-phone 창을 Control + C로 끄고 다시 실행해 주세요.')

command = [sys.executable, str(HERE / 'bridge.py'), '--http', str(args.http)] + (['--serial', args.serial] if args.serial else [])
server = subprocess.Popen(command)
tunnel = None
try:
    time.sleep(1)
    tunnel = subprocess.Popen(
        ['ssh', '-F', '/dev/null', '-T', '-o', 'PubkeyAuthentication=no', '-o', 'StrictHostKeyChecking=accept-new',
         '-o', 'ServerAliveInterval=30', '-o', 'ExitOnForwardFailure=yes',
         '-R', f'80:localhost:{args.http}', 'nokey@localhost.run'],
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors='ignore')
    current = None
    for line in tunnel.stdout:                       # 무료 주소는 가끔 바뀌므로 계속 지켜봅니다.
        found = re.search(r'https://[a-z0-9]+(\.app)?\.lhr\.life', line)
        if not found or found[0] == current:
            continue
        current = found[0]
        print(f'\n  어디서나 접속: {current}\n  QR 이미지: {QR.name} (주소가 바뀌면 QR도 새로 만듭니다)\n', flush=True)
        if subprocess.run(['swift', str(HERE / 'make_qr.swift'), current, str(QR)]).returncode == 0 and not args.no_open:
            subprocess.run(['open', str(QR)])
    print('터널이 끊어졌습니다. 다시 실행해 주세요.')
except KeyboardInterrupt:
    print('\n터널과 서버를 종료합니다.')
finally:
    for process in (tunnel, server):
        if process:
            process.terminate()
