# Mavic mixer adapted from mavic2pro_patrol.py, Copyright 1996-2024 Cyberbotics Ltd.
# Apache License 2.0 (see licenses/Apache-2.0.txt). Changes include velocity
# damping, ramped landing, four-button input and a shared simulation loop.
"""Webots supervisor for simulated youBot and Mavic 2 Pro."""
import math
import socket
import sys
from pathlib import Path
from controller import Supervisor

robot = Supervisor()
dt = int(robot.getBasicTimeStep())
model = robot.getCustomData()
demo = "demo" in sys.argv
root = Path(__file__).resolve().parents[2]
if demo:
    (root / "media").mkdir(exist_ok=True)
    log = (root / (model + ".log")).open("w")
else:
    udp = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    udp.bind(("127.0.0.1", 58266))
    udp.setblocking(False)


def sensor(name):
    device = robot.getDevice(name)
    device.enable(dt)
    return device


if model == "kuka":
    names = ["wheel" + str(i) for i in range(1, 5)]
else:
    names = [side + " propeller" for side in ("front left", "front right", "rear left", "rear right")]
    imu, gyro, gps = map(sensor, ("inertial unit", "gyro", "gps"))
motors = [robot.getDevice(n) for n in names]
for motor in motors:
    motor.setPosition(math.inf)
    motor.setVelocity(0)


def drive(cmd):
    forward = (cmd == "FORWARD") - (cmd == "BACKWARD")
    side = (cmd == "LEFT") - (cmd == "RIGHT")
    return [4 * (forward + sign * side) for sign in (1, -1, -1, 1)]


# Mixer and gains adapted from Cyberbotics' mavic2pro_patrol example.
def fly(cmd, target):
    roll, pitch, _ = imu.getRollPitchYaw()
    gx, gy, _ = gyro.getValues()
    clamp = lambda n: max(-1, min(1, n))
    r = 50 * clamp(roll) + gx + 0.6 * ((cmd == "LEFT") - (cmd == "RIGHT"))
    p = 30 * clamp(pitch) + gy + 0.6 * ((cmd == "BACKWARD") - (cmd == "FORWARD"))
    thrust = 69.1 + 5 * clamp(0.95 * (target - gps.getValues()[2]) - robot.getSelf().getVelocity()[2])
    return [thrust+p-r, -(thrust+p+r), -(thrust-p-r), thrust-p+r]


cmd, peer, last, report = "HOVER", None, -10, -1
target = 0
landing = False
captured = False
while robot.step(dt) != -1:
    t = robot.getTime()
    if demo:
        if model == "kuka":
            cmd = "FORWARD" if t < 1 else "LEFT" if t < 1.6 else "HOVER"
        else:
            cmd = "TAKEOFF" if t < 6 else "FORWARD" if t < 6.4 else "HOVER" if t < 7 else "LAND"
    else:
        for _ in range(32):
            try:
                data, sender = udp.recvfrom(64)
            except BlockingIOError:
                break
            action = data.decode("ascii", "replace")
            if action in ("TAKEOFF", "LAND", "FORWARD", "BACKWARD", "LEFT", "RIGHT", "HOVER", "STOP"):
                cmd, peer, last = action, sender, t
        if t - last > 0.4:
            cmd = "HOVER"
    if model == "dji" and cmd == "TAKEOFF":
        target = 1.5
        landing = False
    elif cmd == "LAND" and target:
        landing = True
    if landing:
        target = max(0.01, target - dt * 0.0005)
        if gps.getValues()[2] < 0.09 and target < 0.1:
            target, landing = 0, False
    velocity = drive(cmd) if model == "kuka" else fly(cmd, target) if target else [0]*4
    for motor, value in zip(motors, velocity):
        motor.setVelocity(value)
    if t - report >= 0.2:
        report = t
        x, y, z = robot.getSelf().getPosition()
        status = f"{model},{cmd},{x:.3f},{y:.3f},{z:.3f}"
        if demo:
            print(t, status, file=log, flush=True)
        elif peer:
            udp.sendto(status.encode(), peer)
    if demo:
        end = 2 if model == "kuka" else 12
        if not captured and t >= end:
            print("Demo complete", model)
            captured = True
        if t > end + 0.5:
            robot.simulationQuit(0)
            break
