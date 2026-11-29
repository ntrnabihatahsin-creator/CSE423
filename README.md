# CSE423
project
# 3D Magical Broomstick Tournament

A 3D flying-sport game built with **Python, PyOpenGL and GLUT**, using only legacy fixed-function OpenGL (no shaders, no external assets, no game engine). You ride a broomstick for the Blue team on a floating sky stadium, racing a Red team of AI opponents to score goals, dodge hazards, and catch the Golden Snitch.

> Everything on screen (the broom, rider, stadium, hoops, balls, HUD and minimap) is drawn procedurally from GL/GLU primitives such as quadrics, quads, triangles, lines and points.

---

## Table of Contents

- [Features](#features)
- [Gameplay](#gameplay)
- [Controls](#controls)
- [Installation](#installation)
- [Running the Game](#running-the-game)
- [Project Structure](#project-structure)
- [How It Works](#how-it-works)
- [Known Issues](#known-issues)
- [Possible Improvements](#possible-improvements)

---

## Features

- **Full 6-DOF-style flight**: position, yaw, pitch and roll, with strafing, climbing and diving
- **Two cameras**: third-person chase camera and first-person view, switchable mid-flight
- **Three ball types**: the Quaffle (main ball), Bludgers (hazards) and the Golden Snitch (instant win)
- **Role-based AI opponents**: Attacker, Defender, Chaser and Seeker, each with its own behaviour
- **Pickup system**: scoring rings plus speed, shield and bonus power-ups that respawn at random positions
- **Ball Guard**: a timed defensive ability with a cooldown
- **Distance fog**: manual depth cueing that blends distant objects toward the sky colour
- **HUD and minimap**: scores, timer, distance-to-objective readouts, event banners and a top-down radar
- **God-Mode autopilot** (cheat): an unbeatable AI that plays for you
- **Pause, restart, title screen and screen shake** on impact
- **Key-hold emulation**: smooth continuous input built on GLUT's key-repeat events

---

## Gameplay

You fly for the **Blue team** against the **Red team (AI)**. A match lasts **3 minutes**.

### Ways to score

| Action | Points |
|---|---|
| Throw the orange Quaffle through a **red hoop** | +10 |
| Catch the **Golden Snitch** | +150 and **instant win** |
| Fly through a **ring pickup** | +15 |
| Collect a **bonus orb** | +30 |

### Hazards and opponents

- **Bludgers** (black balls) drift around the arena. A hit knocks you back, shakes the screen, makes you drop the ball, and gives you a short invulnerability window.
- **AI Attacker** grabs the Quaffle and shoots at your hoops.
- **AI Defender** patrols the red hoops and bats the ball away.
- **AI Chaser** hunts you down while you carry the ball and tackles it loose.
- **AI Seeker** chases the Snitch. It can only catch it in the **final 60 seconds** of the match.

### Power-ups

| Orb | Colour | Effect |
|---|---|---|
| Ring | Gold ring | +15 points on fly-through |
| Speed | Cyan | 1.5x movement speed for 6 seconds |
| Shield | Yellow | 6 seconds of invulnerability to Bludgers |
| Bonus | White | +30 points |

Collected orbs respawn after 8 seconds at a random position on the pitch.

### Ball Guard

While you are carrying the Quaffle, press **V** to raise a green wireframe guard for **3 seconds**. It blocks Chaser tackles and pushes nearby Bludgers away. After use it has an **8 second cooldown**, shown in the HUD.

### Winning

The match ends when time runs out or the Snitch is caught. Higher score wins.

---

## Controls

| Key / Input | Action |
|---|---|
| `B` | Begin match (title screen) |
| `W` / `S` | Fly forward / backward |
| `A` / `D` | Strafe left / right |
| `J` / `L` | Turn (yaw) left / right |
| `I` / `K` | Pitch up / down |
| Arrow keys | Turn and pitch (alternative to J/L/I/K) |
| `R` / `F` | Climb / dive |
| `Q` / `E` | Roll left / right |
| `Space` | Boost (drains boost fuel) |
| `V` | Ball Guard (only while holding the ball) |
| `Left Click` | Shoot the ball |
| `Right Click` or `C` | Toggle first / third person camera |
| `G` | Toggle God-Mode autopilot (cheat) |
| `P` | Pause / resume |
| `0` | Restart the match |

**Tip:** fly *into* the orange ball to catch it, then line up on the red hoops and shoot. Watch the minimap in the bottom-right corner to find the ball and Snitch.

---

## Installation

### Requirements

- Python 3.8 or newer
- A GPU/driver with OpenGL support
- A GLUT implementation (freeglut)

### 1. Clone the repository

```bash
git clone https://github.com/<your-username>/<your-repo>.git
cd <your-repo>
```

### 2. Install PyOpenGL

```bash
pip install PyOpenGL PyOpenGL_accelerate
```

### 3. Install GLUT for your platform

**Windows**
Download `freeglut.dll` (64-bit if you use 64-bit Python) and place it next to the script or in `C:\Windows\System32`. Alternatively, install a PyOpenGL build that bundles it:

```bash
pip install PyOpenGL-accelerate
```

**Linux (Debian / Ubuntu)**

```bash
sudo apt install freeglut3-dev
```

**macOS**
GLUT ships with the system, so no extra step is usually required.

---

## Running the Game

```bash
python final.py
```

The window opens at 1280x720. Press **B** on the title screen to start.

---

## Project Structure

```
.
├── final.py                # Final game: all features, run this one
├── 3D-BroomStickArena.py   # Version 1: base game before the added systems
├── 3D_OpenGL_Intro.py      # Starter template (camera, text, basic shapes)
└── README.md
```

| File | Purpose |
|---|---|
| `final.py` | The complete game. Adds pickup orbs, Ball Guard, distance fog and the tackle grace period on top of Version 1. |
| `3D-BroomStickArena.py` | The earlier version with the arena, broom model, three ball types, AI roles, minimap and God-Mode. |
| `3D_OpenGL_Intro.py` | The introductory OpenGL template the project grew out of. |

---

## How It Works

### Rendering
Everything is immediate-mode OpenGL. `draw_stadium()` builds the floating island, pitch, towers, hoops and clouds; `draw_entities()` draws the balls, pickups, AI riders and the player. The HUD, crosshair and minimap are drawn last using a temporary orthographic projection (`gluOrtho2D`) so they overlay the 3D scene.

### Camera
`setupCamera()` uses `gluPerspective` and `gluLookAt`. Third-person mode follows behind the broom using the player's yaw; first-person mode places the eye on the rider. Screen shake adds random offsets to the camera after Bludger hits.

### Game loop
`idle()` computes a clamped delta time and calls `update_game_physics(dt)`, which advances the match clock, player, ball, Bludgers, Snitch, AI, pickups and particles, then requests a redraw.

### Input
GLUT does not report key-up events in the way this game needs, so `refresh_held()` emulates held keys: each key press extends a short expiry window that adapts to the measured key-repeat rate, giving smooth continuous movement.

### AI
Each AI agent steers toward a target with limited turn rate (`steer_ai_towards`). Targets depend on role and on who holds the ball, which gives a simple but readable team behaviour.

### Distance fog
The fixed-function pipeline fog is not used. Instead `fog_color()` blends an object's colour toward the sky colour based on its distance from the player, between `FOG_START` and `FOG_END`.

---

## Known Issues

- The title screen mentions **X** (shoot), **Z** (full stop) and **ESC** (quit), but these keys are not currently wired up in `final.py`. Use **Left Click** to shoot.
- The exit branch for `P` is unreachable because `P` is already used for pause, so there is currently no quit key. Close the window to exit.
- The HUD and title text describe a throttle system ("W builds throttle"), but movement is currently direct: the broom moves while the key is held.
- The window title still reads "Version 1".
- `MOVE_SPEED` is changed at runtime by the speed power-up; `BOOST_REGEN_PER_SEC` is defined but boost fuel does not currently regenerate.
- The Bludger update applies `dt` to the x-axis only, so Bludger motion is slightly frame-rate dependent on the y and z axes.

---

## Possible Improvements

- Add keyboard handling for `X`, `Z` and `ESC`
- Boost fuel regeneration and a fuel bar on the HUD
- Real fixed-function lighting and fog (`GL_LIGHTING`, `GL_FOG`)
- Sound effects and background music
- Difficulty levels for the AI
- Multiplayer or a second human-controlled rider

---

## Built With

- [Python](https://www.python.org/)
- [PyOpenGL](https://pyopengl.sourceforge.net/)
- GLUT / freeglut

## License

Add your preferred license here (for example MIT) and include a `LICENSE` file.
