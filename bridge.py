"""USB serial to local Webots, with optional simulated button frames."""
import argparse
import socket
import time
from functools import reduce
from operator import xor

DEST = ("127.0.0.1", 58266)
ACTIONS = {"FORWARD", "BACKWARD", "LEFT", "RIGHT", "TAKEOFF", "LAND", "HOVER", "STOP"}


def frame(body):
    data = body.encode("ascii")
    return b"$" + data + b"*%02X\n" % reduce(xor, data, 0)


def parse(line, previous=None):
    if len(line) > 64 or not line.endswith(b"\n"):
        raise ValueError("partial or oversized")
    body = line[1:].split(b"*")[0].decode("ascii")
    if frame(body) != line:
        raise ValueError("checksum or framing")
    tag, seq, action = body.split(",")
    if tag != "CMD" or action not in ACTIONS or not seq.isdecimal():
        raise ValueError("unknown command")
    seq = int(seq)
    if seq > 65535 or previous is not None and not 0 < (seq - previous) % 65536 < 32768:
        raise ValueError("stale sequence")
    return seq, action


def run(port, mock):
    previous = None
    start = last = time.monotonic()
    counter = 0
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as udp:
        udp.bind(("127.0.0.1", 0))
        udp.setblocking(False)
        while True:
            elapsed = time.monotonic() - start
            if mock:
                if elapsed >= 14:
                    return
                action = ("TAKEOFF" if elapsed < 1 else "HOVER" if elapsed < 6 else
                          "FORWARD" if elapsed < 6.4 else "HOVER" if elapsed < 7 else "LAND")
                line = frame(f"CMD,{counter},{action}")
                counter += 1
                time.sleep(0.05)
            else:
                line = port.read_until(b"\n", 65)
            now = time.monotonic()
            try:
                previous, action = parse(line, previous if now - last < 1 else None)
            except ValueError:
                pass
            else:
                last = now
                udp.sendto(action.encode(), DEST)
            try:
                packet, addr = udp.recvfrom(128)
            except (BlockingIOError, ConnectionResetError):
                continue
            if addr == DEST:
                reply = frame(f"SIM,{previous}," + packet.decode("ascii"))
                print(reply.decode().strip(), flush=True)
                if port:
                    port.write(reply)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--port")
    group.add_argument("--mock", action="store_true")
    args = parser.parse_args()
    if args.mock:
        run(None, True)
    else:
        import serial
        with serial.Serial(args.port, 115200, timeout=0.05) as device:
            run(device, False)
