"""Capture a fixed external camera in the scripted Webots worlds."""
from pathlib import Path
from controller import Robot

robot = Robot()
step = int(robot.getBasicTimeStep())
model = robot.getCustomData()
camera = robot.getDevice("scene")
camera.enable(step)
while robot.step(step) != -1:
    if robot.getTime() >= (1.9 if model == "kuka" else 6.5):
        folder = Path(__file__).resolve().parents[2] / "media"
        folder.mkdir(exist_ok=True)
        camera.saveImage(str(folder / (model + ".jpg")), 96)
        break
