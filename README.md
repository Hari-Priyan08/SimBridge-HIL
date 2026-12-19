<div align="center">

# SimBridge · ESP8266 × Webots

**Four buttons. One controller. Two robots.**

[![NodeMCU and Python](https://github.com/Hari-Priyan08/SimBridge-HIL/actions/workflows/check.yml/badge.svg)](https://github.com/Hari-Priyan08/SimBridge-HIL/actions/workflows/check.yml)
![Webots](https://img.shields.io/badge/Webots-R2025a-265487)
![Serial](https://img.shields.io/badge/USB_serial-115200-14776e)

[Run the demos](#run-the-demos) · [Wire the buttons](#wire-the-buttons) · [Firmware](firmware/buttons/buttons.ino) · [Bridge](bridge.py) · [Webots controller](controllers/pilot/pilot.py)

</div>

| KUKA youBot · Ground | DJI Mavic 2 Pro · Air |
|:---:|:---:|
| [![KUKA youBot after strafing in Webots](media/kuka.jpg)](media/kuka.jpg) | [![DJI Mavic 2 Pro airborne in Webots](media/dji.jpg)](media/dji.jpg) |
| [Drive the base](worlds/kuka.wbt) · [Position log](media/kuka.csv) | [Fly the simulation](worlds/dji.wbt) · [Flight log](media/dji.csv) |

I built a four-button controller to explore how the same physical input translates into different kinds of motion. Press **Left** on the youBot and the wheels spin in opposing pairs to move sideways. On the Mavic, that same button changes the roll command while the flight controller adjusts the four propellers.

The ESP8266 handles the buttons. A laptop runs the Python bridge and Webots physics. I can switch robots by opening a different world without reflashing the board.

## Run the demos

Install **Webots R2025a** with Python 3.12 available to Webots. Clone the entire project so the controllers stay beside the worlds. Webots may need internet access on first launch to load the Cyberbotics models.

```sh
git clone https://github.com/Hari-Priyan08/SimBridge-HIL.git
cd SimBridge-HIL
python -m unittest discover -v
```

Open either demo in Webots and press Play. These scripted runs work without a board. Each demo writes a JPEG to `media/`, logs positions in the project root and **closes its Webots instance** when finished. Save other work first.

| Demo | Motion sequence | Recorded observation |
|---|---|---|
| [youBot](worlds/kuka_demo.wbt) | Forward for 1 s, strafe left for 0.6 s, stop | At 1.888 s the base was at x = 0.200 m and y = 0.117 m. |
| [Mavic](worlds/dji_demo.wbt) | Take off, pitch forward, level out and descend | At 6.464 s the body was at z = 1.590 m. It settled at z = 0.066 m by 12.080 s. |

Both photos above are **Webots camera exports** from these scripted sequences. The logs report world coordinates in metres. The drone's body origin sits above the ground when landed.

## Wire the buttons

Connect one terminal of each normally open button to the indicated NodeMCU pin and the other to GND. The firmware enables internal pull-ups and waits for 30 ms of stable input.

| Button | ESP8266 NodeMCU | youBot base | Mavic |
|---|---|---|---|
| Forward | D1 · GPIO5 | Drive forward | Pitch forward |
| Backward | D2 · GPIO4 | Reverse | Pitch back |
| Left | D5 · GPIO14 | Strafe left | Roll left |
| Right | D6 · GPIO12 | Strafe right | Roll right |
| Forward + Backward | D1 + D2 | Stop | Take off toward 1.5 m |
| Left + Right | D5 + D6 | Stop | Begin descent |
| Release | All open | Stop | Level out and maintain the altitude target, or finish landing |

## Connect the hardware

1. In Arduino IDE install ESP8266 core **3.1.2**, select **NodeMCU 1.0 (ESP-12E Module)** and upload [buttons.ino](firmware/buttons/buttons.ino). Close Serial Monitor.
2. Open [kuka.wbt](worlds/kuka.wbt) or [dji.wbt](worlds/dji.wbt) in Webots. Run just one interactive world at **real-time speed**.
3. From the repository root, install the bridge dependency and substitute your board's port for COM5.

```sh
python -m pip install -r requirements.txt
python -m serial.tools.list_ports
python bridge.py --port COM5
```

For a board-free check of the same bridge, use `python bridge.py --mock` instead. Start the interactive world first. The 14-second sequence includes a brief forward command and a landing request. Watch the terminal for position feedback.

## What crosses the wire

```mermaid
flowchart LR
    B["Four switches"] -->|Active low| E["ESP8266"]
    E -->|USB · 20 Hz| P["Python bridge"]
    P -->|UDP · localhost| W["Webots"]
    W -->|Position and command| P
    P -->|SIM frame| E
```

The board sends `$CMD,sequence,action*HH` followed by a newline. HH is the two-digit hexadecimal XOR of the bytes between the dollar sign and asterisk. The bridge rejects broken frames, unknown commands and stale sequence numbers. It accepts the 65535 → 0 wrap and resynchronizes after one second of silence.

Webots listens on `127.0.0.1:58266`. Every 0.2 simulation seconds it returns the model, command and XYZ position. The bridge displays that feedback and sends it back over USB. The current firmware drains the reply without displaying it.

**Control limits** — After 0.4 simulation seconds without a command the base stops or the drone levels out. The drone can drift horizontally. Landing continues once requested. The KUKA controls move the base only. The flight logic is for the simulated Mavic only.

## How I use it

- Demonstrate the difference between wheel mixing and quadrotor stabilization with the same four switches.
- Check serial framing and communication loss before adding a display or more inputs.
- Compare ground travel and aerial drift using the [recorded CSV files](media/).

## Credits and verification

Project by [Hari Priyan R](https://github.com/Hari-Priyan08). The Webots R2025a [youBot](https://github.com/cyberbotics/webots/tree/R2025a/projects/robots/kuka/youbot) and [Mavic](https://github.com/cyberbotics/webots/tree/R2025a/projects/robots/dji/mavic) models are supplied by Cyberbotics. The Mavic mixer adapts their [patrol example](https://github.com/cyberbotics/webots/blob/R2025a/projects/robots/dji/mavic/controllers/mavic2pro_patrol/mavic2pro_patrol.py) under [Apache 2.0](licenses/Apache-2.0.txt).

The scripted simulation runs and protocol tests cover the software. Physical button timing and the full USB link still need a bench check with this pin layout.
