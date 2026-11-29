from OpenGL.GL import *
from OpenGL.GLUT import *
from OpenGL.GLU import *

import math
import random
import time
import sys

PI = math.pi
WINDOW_WIDTH = 1280
WINDOW_HEIGHT = 720

PITCH_WIDTH = 550
PITCH_LENGTH = 900
PITCH_HEIGHT_LIMIT = 600

GOAL_POSITIONS_BLUE = [(-160, -PITCH_LENGTH + 60, 200), (0, -PITCH_LENGTH + 40, 270), (160, -PITCH_LENGTH + 60, 200)]
GOAL_POSITIONS_RED  = [(-160,  PITCH_LENGTH - 60, 200), (0,  PITCH_LENGTH - 40, 270), (160,  PITCH_LENGTH - 60, 200)]
RING_RADIUS = 48


def vec_add(a, b):
    return (a[0] + b[0], a[1] + b[1], a[2] + b[2])

def vec_sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])

def vec_mul(a, s):
    return (a[0] * s, a[1] * s, a[2] * s)

def vec_length(v):
    return math.sqrt(v[0] * v[0] + v[1] * v[1] + v[2] * v[2])

def normalize(v):
    length = vec_length(v)
    if length == 0:
        return (0.0, 0.0, 0.0)
    return (v[0] / length, v[1] / length, v[2] / length)

def distance(a, b):
    return vec_length(vec_sub(a, b))

def clamp(value, minimum, maximum):
    return max(minimum, min(maximum, value))

def fog_color(base_color, obj_pos, ref_pos=None):
    """Blends base_color toward the sky color as distance from the viewer
    increases, faking depth cueing since the template has no GL_FOG/lighting."""
    if ref_pos is None:
        ref_pos = player.pos
    d = distance(obj_pos, ref_pos)
    t = clamp((d - FOG_START) / (FOG_END - FOG_START), 0.0, 1.0) * FOG_MAX_BLEND
    r = base_color[0] + (SKY_COLOR[0] - base_color[0]) * t
    g = base_color[1] + (SKY_COLOR[1] - base_color[1]) * t
    b = base_color[2] + (SKY_COLOR[2] - base_color[2]) * t
    glColor3f(r, g, b)

# GAME STATE
class GameState:
    def __init__(self):
        self.score_player = 0
        self.score_ai = 0
        self.match_time = 180.0
        self.game_over = False
        self.winner_msg = ""
        self.event_banner = "TAP W A FEW TIMES FOR THROTTLE, J/L TO STEER. GRAB THE ORANGE BALL!"
        self.event_banner_timer = 8.0
        self.started = False
        self.paused = False
        self.first_person = False
        self.cheat_mode = False
        self.boost_fuel = 100.0
        self.screen_shake = 0.0

game = GameState()


# PLAYER (6DOF flight: pos/yaw/pitch/roll)
MOVE_SPEED = 420.0      
BOOST_MULT = 2.4
TURN_RATE = 140.0        
PITCH_RATE = 110.0      
ROLL_RATE = 150.0       
CHEAT_SPEED = 480.0     
INITIAL_GRACE = 0.12       
MIN_MEASURED_GRACE = 0.035  
GRACE_SAFETY_MARGIN = 1.2  
BOOST_DRAIN_PER_SEC = 30.0
BOOST_REGEN_PER_SEC = 12.0
TACKLE_GRACE = 0.6

# Ball Guard 
GUARD_DURATION = 3.0        
GUARD_COOLDOWN = 8.0        
GUARD_REPEL_RADIUS = 70.0   

# Ring pickups & power-up orbs 
ORB_COLORS = {
    'ring':   (1.0, 0.85, 0.0),
    'speed':  (0.2, 0.9, 1.0),
    'shield': (0.95, 0.75, 0.1),
    'bonus':  (1.0, 1.0, 1.0),
}
ORB_POINTS = {'ring': 15, 'speed': 0, 'shield': 0, 'bonus': 30}
ORB_RESPAWN_TIME = 8.0      
ORB_CATCH_PAD = 18.0        
BASE_MOVE_SPEED = MOVE_SPEED
SPEED_ORB_MULT = 1.5
SPEED_ORB_DURATION = 6.0
speed_orb_timer = 0.0

# Distance fog 
SKY_COLOR = (0.42, 0.65, 0.92)
FOG_START = 500.0
FOG_END = 2600.0     
FOG_MAX_BLEND = 0.6   

held_keys = {}      
held_special = {}    
last_event_keys = {}   
last_event_special = {} 

class Player:
    def __init__(self):
        self.reset()

    def reset(self):
        self.pos = [0.0, -500.0, 180.0]
        self.yaw = 0.0
        self.pitch = 0.0
        self.roll = 0.0
        self.has_ball = False
        self.invulnerable_timer = 0.0
        self.shield_rotation = 0.0
        self.throttle = 0.0
        self.boost_timer = 0.0
        self.guard_timer = 0.0
        self.guard_cooldown_timer = 0.0

    def get_forward_vector(self):
        rad_yaw = math.radians(self.yaw)
        rad_pitch = math.radians(self.pitch)
        fx = -math.sin(rad_yaw) * math.cos(rad_pitch)
        fy = math.cos(rad_yaw) * math.cos(rad_pitch)
        fz = math.sin(rad_pitch)
        return (fx, fy, fz)

    def get_right_vector(self):
        rad_yaw = math.radians(self.yaw)
        return (math.cos(rad_yaw), math.sin(rad_yaw), 0.0)

player = Player()

# THREE BALL TYPES
class MainBall:
    """Quaffle: Score goals through the 3 rings (+10 points)."""
    def __init__(self):
        self.reset()

    def reset(self):
        self.pos = [0.0, 0.0, 160.0]
        self.vel = [0.0, 0.0, 0.0]
        self.carrier = None
        self.cooldown = 0.0
        self.possession_timer = 0.0

main_ball = MainBall()

class DangerBall:
    """Bludgers: Heavy hazard orbs that knock players off course."""
    def __init__(self, start_pos):
        self.start_pos = list(start_pos)
        self.pos = list(start_pos)
        self.reset()

    def reset(self):
        self.pos = list(self.start_pos)
        self.vel = [random.uniform(-3, 3), random.uniform(-3, 3), random.uniform(-2, 2)]
        self.change_direction_timer = random.uniform(1, 3)

danger_balls = [
    DangerBall([-250, -100, 220]),
    DangerBall([250, 100, 260])
]

class PickupOrb:
    """Unified pickup: 'ring' scores points on flythrough, 'speed'/'shield'/
    'bonus' are power-ups. One class, one collision + respawn system."""
    def __init__(self, pos, orb_type, radius=18):
        self.pos = list(pos)
        self.orb_type = orb_type
        self.radius = radius
        self.active = True
        self.respawn_timer = 0.0
        self.pulse_phase = random.uniform(0, 2 * PI)

def random_pitch_position():
    return [
        random.uniform(-PITCH_WIDTH + 80, PITCH_WIDTH - 80),
        random.uniform(-PITCH_LENGTH + 80, PITCH_LENGTH - 80),
        random.uniform(120, PITCH_HEIGHT_LIMIT - 80)
    ]

pickup_orbs = [
    PickupOrb([-200, 300, 220], 'ring'),
    PickupOrb([200, -300, 260], 'ring'),
    PickupOrb([0, 500, 300], 'ring'),
    PickupOrb([-300, -200, 200], 'speed'),
    PickupOrb([300, 200, 240], 'shield'),
    PickupOrb([0, -500, 280], 'bonus'),
]

class GoldenTarget:
 
    def __init__(self):
        self.reset()

    def reset(self):
        self.pos = [0.0, 0.0, 320.0]
        self.is_caught = False
        self.wing_angle = 0.0
        self.time_offset = random.uniform(0, 100)

golden_target = GoldenTarget()

# MULTI-ROLE AI OPPONENTS
ATTACKER = 0
DEFENDER = 1
CHASER = 2
SEEKER = 3

class AIAgent:
    def __init__(self, role, team, start_pos):
        self.role = role
        self.team = team
        self.start_pos = list(start_pos)
        self.pos = list(start_pos)
        self.yaw = 180.0
        self.pitch = 0.0
        self.speed = 1.5
        self.has_ball = False

    def reset(self):
        self.pos = list(self.start_pos)
        self.yaw = 180.0
        self.pitch = 0.0
        self.has_ball = False

ai_opponents = [
    AIAgent(ATTACKER, 'red', [0.0, 400.0, 200.0]),
    AIAgent(DEFENDER, 'red', [0.0, PITCH_LENGTH - 120, 230.0]),
    AIAgent(CHASER, 'red', [-180.0, 250.0, 190.0]),
    AIAgent(SEEKER, 'red', [150.0, 350.0, 310.0])
]

particles = []
clouds = [
    [random.uniform(-800, 800), random.uniform(-1200, 1200), random.uniform(450, 650), random.uniform(50, 90)]
    for _ in range(16)
]

last_frame_time = time.time()
fovY = 75
quadric = None

def get_quadric():
    global quadric
    if quadric is None:
        quadric = gluNewQuadric()
    return quadric

def draw_text(x, y, text, font=GLUT_BITMAP_HELVETICA_18, color=(1, 1, 1)):
    glColor3f(color[0], color[1], color[2])
    glMatrixMode(GL_PROJECTION)
    glPushMatrix()
    glLoadIdentity()
    gluOrtho2D(0, WINDOW_WIDTH, 0, WINDOW_HEIGHT)

    glMatrixMode(GL_MODELVIEW)
    glPushMatrix()
    glLoadIdentity()

    glRasterPos2f(x, y)
    for ch in text:
        glutBitmapCharacter(font, ord(ch))

    glPopMatrix()
    glMatrixMode(GL_PROJECTION)
    glPopMatrix()
    glMatrixMode(GL_MODELVIEW)


def draw_sphere(radius):
    gluSphere(get_quadric(), radius, 20, 20)

def draw_cylinder(radius, height):
    q = get_quadric()
    gluCylinder(q, radius, radius, height, 20, 4)

def draw_cone(base_radius, height):
    q = get_quadric()
    gluCylinder(q, base_radius, 0, height, 16, 8)

def draw_ring(radius, thickness):
    segments = 32
    for i in range(segments):
        angle = 2 * PI * i / segments
        glPushMatrix()
        glTranslatef(radius * math.cos(angle), radius * math.sin(angle), 0)
        gluSphere(get_quadric(), thickness, 8, 8)
        glPopMatrix()

# PLAYER & BROOMSTICK MODEL 

def draw_broom():
    glPushMatrix()

    # 1. Front Wooden Handle Shaft
    glColor3f(0.55, 0.24, 0.08)
    glPushMatrix()
    glTranslatef(0, 55, 0)
    glRotatef(90, 1, 0, 0)
    draw_cylinder(2.2, 75.0)
    glPopMatrix()

    # 2. Spherical Knob on Front Handle
    glColor3f(0.85, 0.35, 0.12)
    glPushMatrix()
    glTranslatef(0, 24, 0)
    draw_sphere(3.8)
    glPopMatrix()

    # 3. Horizontal Golden Torus Ring
    glColor3f(0.96, 0.85, 0.55)
    glPushMatrix()
    glTranslatef(0, -5, 0)
    draw_ring(16.5, 2.0)
    glPopMatrix()

    # 4. Golden-Yellow Seat Orb 
    glColor3f(0.96, 0.82, 0.05)
    glPushMatrix()
    glTranslatef(0, 3, 1.0)
    draw_sphere(9.0)
    # Pink dome cap 
    glColor3f(0.95, 0.62, 0.72)
    glTranslatef(0, 0, 7.5)
    draw_sphere(4.2)
    glPopMatrix()

    # 5. Rear Thick Red Barrel Casing
    glColor3f(0.75, 0.14, 0.08)
    glPushMatrix()
    glTranslatef(0, -18, 0)
    glRotatef(90, 1, 0, 0)
    draw_cylinder(10.8, 34.0)
    glPopMatrix()

    # 6.  Bristle Sticks 
    glColor3f(0.95, 0.52, 0.08)
    bristle_offsets = [
        (0, 0, 28.0),
        (-4, -4, 25.0), (4, -4, 26.0), (-4, 4, 24.0), (4, 4, 27.0),
        (-6, 0, 26.0), (6, 0, 25.0), (0, -6, 27.0), (0, 6, 24.0),
        (-3, -7, 23.0), (3, -7, 25.0), (-3, 7, 24.0), (3, 7, 26.0),
        (-7, -3, 24.0), (7, -3, 27.0), (-7, 3, 25.0), (7, 3, 23.0)
    ]
    for bx, bz, blen in bristle_offsets:
        glPushMatrix()
        glTranslatef(bx, -52, bz)
        glRotatef(90, 1, 0, 0)
        draw_cylinder(1.1, blen)
        glPopMatrix()

    glPopMatrix()

def draw_player_character(is_player=True):
    glPushMatrix()

    
    draw_broom()

    if is_player:
        glColor3f(0.12, 0.32, 0.95)  #  player 
    else:
        glColor3f(0.85, 0.15, 0.15)      # Red team 


    glPushMatrix()
    glTranslatef(0, -12, 6.0)
    draw_sphere(8.8)

    glColor3f(0.96, 0.65, 0.74)
    glTranslatef(0, 0, 12.5)
    draw_sphere(6.2)
    glPopMatrix()

    glPopMatrix()

def draw_wire_orb(radius, segments=28):
    for plane in range(3):
        pts = []
        for i in range(segments):
            angle = 2 * PI * i / segments
            c = radius * math.cos(angle)
            s = radius * math.sin(angle)
            if plane == 0:
                pts.append((c, s, 0))
            elif plane == 1:
                pts.append((c, 0, s))
            else:
                pts.append((0, c, s))
        glBegin(GL_LINES)
        for i in range(segments):
            x1, y1, z1 = pts[i]
            x2, y2, z2 = pts[(i + 1) % segments]
            glVertex3f(x1, y1, z1)
            glVertex3f(x2, y2, z2)
        glEnd()

def draw_god_mode_shield():
    glPushMatrix()
    player.shield_rotation = (player.shield_rotation + 4.0) % 360
    glRotatef(player.shield_rotation, 0, 0, 1)
    glRotatef(player.shield_rotation * 0.7, 1, 0, 0)

    glColor3f(1.0, 0.85, 0.1)
    draw_wire_orb(34.0)

    glColor3f(0.2, 0.9, 1.0)
    draw_wire_orb(28.0)
    glPopMatrix()

# CLEAN FLOATING SKY STADIUM
def draw_stadium():
    glPushMatrix()
    glColor3f(0.25, 0.18, 0.14)
    glBegin(GL_TRIANGLES)
    for (x1, y1), (x2, y2) in [
        ((-PITCH_WIDTH, -PITCH_LENGTH), (PITCH_WIDTH, -PITCH_LENGTH)),
        ((PITCH_WIDTH, -PITCH_LENGTH), (PITCH_WIDTH, PITCH_LENGTH)),
        ((PITCH_WIDTH, PITCH_LENGTH), (-PITCH_WIDTH, PITCH_LENGTH)),
        ((-PITCH_WIDTH, PITCH_LENGTH), (-PITCH_WIDTH, -PITCH_LENGTH))
    ]:
        glVertex3f(x1, y1, 0)
        glVertex3f(x2, y2, 0)
        glVertex3f(0, 0, -280)
    glEnd()
    glPopMatrix()

    glPushMatrix()
    glColor3f(0.12, 0.45, 0.22)
    glBegin(GL_QUADS)
    glVertex3f(-PITCH_WIDTH, -PITCH_LENGTH, 0)
    glVertex3f(PITCH_WIDTH, -PITCH_LENGTH, 0)
    glVertex3f(PITCH_WIDTH, PITCH_LENGTH, 0)
    glVertex3f(-PITCH_WIDTH, PITCH_LENGTH, 0)
    glEnd()
    glColor3f(0.9, 0.85, 0.5)
    boundary_pts = [
        (-PITCH_WIDTH + 20, -PITCH_LENGTH + 20, 2),
        (PITCH_WIDTH - 20, -PITCH_LENGTH + 20, 2),
        (PITCH_WIDTH - 20, PITCH_LENGTH - 20, 2),
        (-PITCH_WIDTH + 20, PITCH_LENGTH - 20, 2)
    ]
    glBegin(GL_LINES)
    for i in range(len(boundary_pts)):
        x1, y1, z1 = boundary_pts[i]
        x2, y2, z2 = boundary_pts[(i + 1) % len(boundary_pts)]
        glVertex3f(x1, y1, z1)
        glVertex3f(x2, y2, z2)
    glEnd()

    circle_pts = []
    for a in range(0, 360, 15):
        rad = math.radians(a)
        circle_pts.append((math.cos(rad) * 180, math.sin(rad) * 180, 2))
    glBegin(GL_LINES)
    for i in range(len(circle_pts)):
        x1, y1, z1 = circle_pts[i]
        x2, y2, z2 = circle_pts[(i + 1) % len(circle_pts)]
        glVertex3f(x1, y1, z1)
        glVertex3f(x2, y2, z2)
    glEnd()
    glPopMatrix()

    tower_locs = [
        (-PITCH_WIDTH - 50, PITCH_LENGTH - 50, (0.15, 0.25, 0.65)),
        (PITCH_WIDTH + 50, PITCH_LENGTH - 50, (0.65, 0.15, 0.15)),
        (-PITCH_WIDTH - 50, -PITCH_LENGTH + 50, (0.65, 0.15, 0.15)),
        (PITCH_WIDTH + 50, -PITCH_LENGTH + 50, (0.15, 0.25, 0.65))
    ]
    for tx, ty, spire_color in tower_locs:
        glPushMatrix()
        glTranslatef(tx, ty, 0)
        fog_color((0.72, 0.72, 0.85), (tx, ty, 0))
        draw_cylinder(45, 380) 
        glTranslatef(0, 0, 380)
        fog_color(spire_color, (tx, ty, 380))
        draw_cone(52, 110)
        glPopMatrix()

    for ix, iy, iz in [(-750, 0, 180), (750, 0, 220), (0, -1150, 250), (0, 1150, 250)]:
        glPushMatrix()
        glTranslatef(ix, iy, iz)
        fog_color((0.35, 0.28, 0.22), (ix, iy, iz))
        draw_sphere(55)
        glTranslatef(0, 0, 65)
        glColor3f(0.2, 0.85, 1.0)
        glScalef(15, 15, 35)
        draw_sphere(1.0)
        glPopMatrix()

    glColor3f(1.0, 1.0, 1.0)
    for cx, cy, cz, cr in clouds:
        glPushMatrix()
        glTranslatef(cx, cy, cz)
        draw_sphere(cr)
        glPopMatrix()

    for gx, gy, gz in GOAL_POSITIONS_BLUE:
        draw_goal_post_and_ring(gx, gy, gz, is_blue=True)
    for gx, gy, gz in GOAL_POSITIONS_RED:
        draw_goal_post_and_ring(gx, gy, gz, is_blue=False)

def draw_goal_post_and_ring(x, y, z, is_blue=True):
    glPushMatrix()
    
    pole_height = z - RING_RADIUS
    glTranslatef(x, y, 0)
    glColor3f(0.95, 0.85, 0.2)
    draw_cylinder(3.5, pole_height)

   
    glPushMatrix()
    glTranslatef(0, 0, pole_height)
    if is_blue:
        glColor3f(0.3, 0.6, 1.0)
    else:
        glColor3f(1.0, 0.3, 0.2)
    draw_sphere(7.0)
    glPopMatrix()

    glTranslatef(0, 0, z)
    glRotatef(90, 1, 0, 0)
    glColor3f(1.0, 0.88, 0.0)
    draw_ring(RING_RADIUS, 4.5)
    glPopMatrix()

# BALLS & ENTITY RENDERING
def draw_entities():
    # Quaffle
    glPushMatrix()
    glTranslatef(main_ball.pos[0], main_ball.pos[1], main_ball.pos[2])
    glColor3f(0.65, 0.12, 0.12)
    draw_sphere(16.0)
    glPopMatrix()

    # Black Danger Ball
    for db in danger_balls:
        glPushMatrix()
        glTranslatef(db.pos[0], db.pos[1], db.pos[2])
        glColor3f(0.12, 0.12, 0.16)
        draw_sphere(20.0)
        glPopMatrix()

    # Golden Snitch
    if not golden_target.is_caught:
        glPushMatrix()
        glTranslatef(golden_target.pos[0], golden_target.pos[1], golden_target.pos[2])
        glColor3f(1.0, 0.85, 0.0)
        draw_sphere(6.5)

        golden_target.wing_angle = (golden_target.wing_angle + 35) % 360
        wing_flap = math.sin(math.radians(golden_target.wing_angle)) * 25
        for side in [-1, 1]:
            glPushMatrix()
            glRotatef(side * (45 + wing_flap), 0, 1, 0)
            glColor3f(0.9, 0.95, 1.0)
            glBegin(GL_TRIANGLES)
            glVertex3f(0, 0, 0)
            glVertex3f(side * 18, -3, 5)
            glVertex3f(side * 14, 3, 10)
            glEnd()
            glPopMatrix()
        glPopMatrix()

    # Pickup Orbs 
    for orb in pickup_orbs:
        if not orb.active:
            continue
        glPushMatrix()
        glTranslatef(orb.pos[0], orb.pos[1], orb.pos[2])
        pulse = 1.0 + 0.15 * math.sin(orb.pulse_phase)
        fog_color(ORB_COLORS[orb.orb_type], orb.pos)
        if orb.orb_type == 'ring':
            glScalef(pulse, pulse, pulse)
            draw_ring(orb.radius, 3.0)
        else:
            draw_sphere(orb.radius * 0.5 * pulse)
        glPopMatrix()

    # Opponents
    for ai in ai_opponents:
        glPushMatrix()
        glTranslatef(ai.pos[0], ai.pos[1], ai.pos[2])
        glRotatef(ai.yaw, 0, 0, 1)
        glRotatef(ai.pitch, 1, 0, 0)
        draw_player_character(is_player=False)
        glPopMatrix()

    #  third-person view
    if not game.first_person:
        glPushMatrix()
        glTranslatef(player.pos[0], player.pos[1], player.pos[2])
        glRotatef(player.yaw, 0, 0, 1)
        glRotatef(player.pitch, 1, 0, 0)
        glRotatef(player.roll, 0, 1, 0)
        draw_player_character(is_player=True)

        if game.cheat_mode:
            draw_god_mode_shield()
        elif player.guard_timer > 0:
            glColor3f(0.2, 1.0, 0.4)
            draw_wire_orb(30.0)
        glPopMatrix()

    # Broom Particles
    glPointSize(4.5)
    glBegin(GL_POINTS)
    for p in particles:
        glColor3f(p['color'][0], p['color'][1], p['color'][2])
        glVertex3f(p['pos'][0], p['pos'][1], p['pos'][2])
    glEnd()

# Player Movement
def clamp_player_bounds():
    player.pos[0] = clamp(player.pos[0], -PITCH_WIDTH + 30, PITCH_WIDTH - 30)
    player.pos[1] = clamp(player.pos[1], -PITCH_LENGTH + 30, PITCH_LENGTH - 30)
    player.pos[2] = clamp(player.pos[2], 35, PITCH_HEIGHT_LIMIT)

def emit_broom_particle(boosting=False):
    forward = player.get_forward_vector()
    particles.append({
        'pos': list(vec_sub(player.pos, vec_mul(forward, 55))),
        'vel': [random.uniform(-0.5, 0.5), random.uniform(-0.5, 0.5), random.uniform(-0.5, 0.5)],
        'life': 0.8,
        'color': (0.3, 0.8, 1.0) if boosting else (0.95, 0.85, 0.2)
    })

def update_player(dt):
    if game.game_over:
        return

    if game.cheat_mode:
        run_god_mode_autopilot(dt)
        clamp_player_bounds()
        return
    apply_held_input(dt)
    clamp_player_bounds()

def apply_held_input(dt):
    if game.game_over or game.cheat_mode:
        return

    now = time.time()
    forward = player.get_forward_vector()
    right = player.get_right_vector()
    moved = False

    if held_keys.get(b'w', 0) > now:
        player.pos = list(vec_add(player.pos, vec_mul(forward, MOVE_SPEED * dt)))
        moved = True
    if held_keys.get(b's', 0) > now:
        player.pos = list(vec_add(player.pos, vec_mul(forward, -MOVE_SPEED * dt)))
        moved = True
    if held_keys.get(b'a', 0) > now:
        player.pos = list(vec_add(player.pos, vec_mul(right, -MOVE_SPEED * dt)))
        moved = True
    if held_keys.get(b'd', 0) > now:
        player.pos = list(vec_add(player.pos, vec_mul(right, MOVE_SPEED * dt)))
        moved = True
    if held_keys.get(b'r', 0) > now:
        player.pos[2] += MOVE_SPEED * dt
        moved = True
    if held_keys.get(b'f', 0) > now:
        player.pos[2] -= MOVE_SPEED * dt
        moved = True
    if held_keys.get(b' ', 0) > now and game.boost_fuel > 0:
        player.pos = list(vec_add(player.pos, vec_mul(forward, MOVE_SPEED * BOOST_MULT * dt)))
        game.boost_fuel = clamp(game.boost_fuel - BOOST_DRAIN_PER_SEC * dt, 0, 100)
        moved = True
        if random.random() < dt * 12:
            emit_broom_particle(boosting=True)

    if held_keys.get(b'j', 0) > now:
        player.yaw = (player.yaw - TURN_RATE * dt) % 360
    if held_keys.get(b'l', 0) > now:
        player.yaw = (player.yaw + TURN_RATE * dt) % 360
    if held_keys.get(b'i', 0) > now:
        player.pitch = clamp(player.pitch - PITCH_RATE * dt, -75, 75)
    if held_keys.get(b'k', 0) > now:
        player.pitch = clamp(player.pitch + PITCH_RATE * dt, -75, 75)
    if held_keys.get(b'q', 0) > now:
        player.roll -= ROLL_RATE * dt
    if held_keys.get(b'e', 0) > now:
        player.roll += ROLL_RATE * dt

    if held_special.get(GLUT_KEY_UP, 0) > now:
        player.pitch = clamp(player.pitch - PITCH_RATE * dt, -75, 75)
    if held_special.get(GLUT_KEY_DOWN, 0) > now:
        player.pitch = clamp(player.pitch + PITCH_RATE * dt, -75, 75)
    if held_special.get(GLUT_KEY_LEFT, 0) > now:
        player.yaw = (player.yaw - TURN_RATE * dt) % 360
    if held_special.get(GLUT_KEY_RIGHT, 0) > now:
        player.yaw = (player.yaw + TURN_RATE * dt) % 360

    if moved:
        clamp_player_bounds()
        if random.random() < dt * 12:
            emit_broom_particle(boosting=False)

# UNBEATABLE GOD-MODE AUTOPILOT
def fly_towards(target, dt):
    direction_vec = vec_sub(target, player.pos)
    dist = vec_length(direction_vec)
    if dist > 0.01:
        direction = normalize(direction_vec)
        player.pos = list(vec_add(player.pos, vec_mul(direction, CHEAT_SPEED * dt)))
        player.yaw = math.degrees(math.atan2(-direction[0], direction[1])) % 360
        flat_dist = math.sqrt(direction[0] ** 2 + direction[1] ** 2)
        player.pitch = clamp(math.degrees(math.atan2(direction[2], max(0.001, flat_dist))), -75, 75)

    if random.random() < 0.8:
        particles.append({
            'pos': list(player.pos),
            'vel': [random.uniform(-0.6, 0.6), random.uniform(-0.6, 0.6), random.uniform(-0.6, 0.6)],
            'life': 0.7,
            'color': (1.0, 0.85, 0.1)
        })
    return dist

def run_god_mode_autopilot(dt):
    game.boost_fuel = 100.0

    #  Catch the Snitch 
    if not golden_target.is_caught:
        dist = fly_towards(golden_target.pos, dt)
        if dist < 45:
            golden_target.is_caught = True
            game.score_player += 150
            game.game_over = True
            game.winner_msg = "GLORIOUS VICTORY! BLUE TEAM CAPTURED THE SNITCH!"
            trigger_banner(" GOD-MODE CAUGHT THE SNITCH! INSTANT MATCH WIN! CHEATER CHEATER!")
        return

    # Holding the ball
    if main_ball.carrier == 'player':
        target_ring = GOAL_POSITIONS_RED[1]
        shoot_pos = (target_ring[0], target_ring[1] - 150, target_ring[2])
        fly_towards(shoot_pos, dt)
        if distance(player.pos, target_ring) < 320:
            throw_player_ball()
            trigger_banner(" GOD-MODE LASER SHOT FIRED AT GOAL! ")
        return

    # Retrieve the main ball 
    dist = fly_towards(main_ball.pos, dt)
    if isinstance(main_ball.carrier, AIAgent) and distance(player.pos, main_ball.carrier.pos) < 55:
        main_ball.carrier.has_ball = False
        main_ball.carrier = 'player'
        player.has_ball = True
        main_ball.possession_timer = 0.0
        trigger_banner(" GOD-MODE INSTANTLY STOLE THE BALL!")
    elif main_ball.carrier is None and dist < 50:
        main_ball.carrier = 'player'
        player.has_ball = True
        trigger_banner("GOD-MODE RETRIEVED THE MAIN BALL!")

# BALL / GOAL / AI LOGIC

def get_ai_forward(ai):
    rad_yaw = math.radians(ai.yaw)
    rad_pitch = math.radians(ai.pitch)
    fx = -math.sin(rad_yaw) * math.cos(rad_pitch)
    fy = math.cos(rad_yaw) * math.cos(rad_pitch)
    fz = math.sin(rad_pitch)
    return (fx, fy, fz)

def steer_ai_towards(ai, target_pos, max_turn=2.5):
    dx = target_pos[0] - ai.pos[0]
    dy = target_pos[1] - ai.pos[1]
    dz = target_pos[2] - ai.pos[2]

    target_yaw = math.degrees(math.atan2(-dx, dy)) % 360
    diff_yaw = (target_yaw - ai.yaw + 180) % 360 - 180
    ai.yaw += max(-max_turn, min(max_turn, diff_yaw))

    dist_xy = math.sqrt(dx * dx + dy * dy)
    target_pitch = math.degrees(math.atan2(dz, max(1.0, dist_xy)))
    diff_pitch = target_pitch - ai.pitch
    ai.pitch += max(-max_turn, min(max_turn, diff_pitch))

    fwd = get_ai_forward(ai)
    ai.pos[0] += fwd[0] * ai.speed
    ai.pos[1] += fwd[1] * ai.speed
    ai.pos[2] += fwd[2] * ai.speed

def update_ai_opponents(dt):
    for ai in ai_opponents:
        if ai.role == ATTACKER:
            if main_ball.carrier == ai:
                target_ring = GOAL_POSITIONS_BLUE[1]
                steer_ai_towards(ai, [target_ring[0], target_ring[1] + 180, target_ring[2]], max_turn=4.0)
                if math.dist(ai.pos, target_ring) < 260:
                    ai.has_ball = False
                    main_ball.carrier = None
                    main_ball.cooldown = 1.5
                    main_ball.vel = [0, -14.0, 2.5]
                    trigger_banner("AI ATTACKER FIRED AT YOUR GOAL RINGS!")
            elif main_ball.carrier is None:
                steer_ai_towards(ai, main_ball.pos, max_turn=4.0)
                if math.dist(ai.pos, main_ball.pos) < 60 and main_ball.cooldown <= 0:
                    main_ball.carrier = ai
                    ai.has_ball = True
                    trigger_banner("RED TEAM ATTACKER GAINED POSSESSION OF THE BALL!")
            else:
                steer_ai_towards(ai, [0, 200, 180], max_turn=2.0)

        elif ai.role == DEFENDER:
            defend_x = math.sin(time.time() * 1.5) * 160
            defend_pos = [defend_x, PITCH_LENGTH - 140, 220]
            steer_ai_towards(ai, defend_pos, max_turn=3.0)
            if math.dist(ai.pos, main_ball.pos) < 55 and main_ball.carrier != ai:
                main_ball.vel = [random.uniform(-4, 4), -8.0, random.uniform(2, 6)]
                trigger_banner("DEFENDER BLOCKED THE BALL!")

        elif ai.role == CHASER:
            if main_ball.carrier == 'player':
                if not game.cheat_mode:
                    steer_ai_towards(ai, player.pos, max_turn=4.5)
                    if math.dist(ai.pos, player.pos) < 38 and main_ball.possession_timer > TACKLE_GRACE and player.guard_timer <= 0:
                        drop_ball()
                        trigger_banner("CHASER TACKLED YOU! THE BALL IS LOOSE!")
            elif main_ball.carrier is None:
                steer_ai_towards(ai, main_ball.pos, max_turn=4.0)
            else:
                steer_ai_towards(ai, [0, -100, 200], max_turn=2.5)

        elif ai.role == SEEKER:
            if not golden_target.is_caught:
                steer_ai_towards(ai, golden_target.pos, max_turn=2.5)
                if math.dist(ai.pos, golden_target.pos) < 22 and game.match_time < 60.0 and not game.cheat_mode:
                    golden_target.is_caught = True
                    game.score_ai += 150
                    trigger_banner("OPPONENT SEEKER CAUGHT THE GOLDEN SNITCH! +150 RED TEAM!")
                    game.game_over = True
                    game.winner_msg = "DEFEAT! THE OPPONENT SEEKER WON THE MATCH!"

def drop_ball():
    if main_ball.carrier == 'player':
        main_ball.carrier = None
        player.has_ball = False
        main_ball.cooldown = 1.0
        fwd = player.get_forward_vector()
        main_ball.vel = [fwd[0] * 5.0, fwd[1] * 5.0, fwd[2] * 5.0]

def throw_player_ball():
    if main_ball.carrier == 'player':
        main_ball.carrier = None
        player.has_ball = False
        main_ball.cooldown = 0.8
        fwd = player.get_forward_vector()
        throw_power = 22.0 if game.cheat_mode else 16.0
        main_ball.vel = [fwd[0] * throw_power, fwd[1] * throw_power, fwd[2] * throw_power + (0.5 if game.cheat_mode else 1.5)]
        trigger_banner("YOU SHOT THE MAIN BALL TOWARDS THE GOAL!")

def check_goal_scoring():
    for gx, gy, gz in GOAL_POSITIONS_RED:
        if math.dist(main_ball.pos, [gx, gy, gz]) < RING_RADIUS + 12:
            if abs(main_ball.pos[1] - gy) < 35 and main_ball.vel[1] > 0:
                game.score_player += 10
                trigger_banner(" GOAL! 10 POINTS FOR BLUE TEAM!")
                reset_ball_center()
                return

    for gx, gy, gz in GOAL_POSITIONS_BLUE:
        if math.dist(main_ball.pos, [gx, gy, gz]) < RING_RADIUS + 8:
            if abs(main_ball.pos[1] - gy) < 30 and main_ball.vel[1] < 0:
                game.score_ai += 10
                trigger_banner(" GOAL! RED TEAM SCORED 10 POINTS!")
                reset_ball_center()
                return

def reset_ball_center():
    main_ball.carrier = None
    player.has_ball = False
    for ai in ai_opponents:
        ai.has_ball = False
    main_ball.pos = [0.0, 0.0, 180.0]
    main_ball.vel = [0.0, 0.0, 0.0]
    main_ball.cooldown = 1.5

def trigger_banner(text):
    game.event_banner = text
    game.event_banner_timer = 3.5

# BALL GUARD (defend the ball)
def activate_guard():
    if player.has_ball and player.guard_cooldown_timer <= 0 and not game.game_over:
        player.guard_timer = GUARD_DURATION
        player.guard_cooldown_timer = GUARD_COOLDOWN
        trigger_banner("BALL GUARD ACTIVE! TACKLES AND BLUDGERS BLOCKED!")

def update_guard(dt):
    if player.guard_timer > 0:
        player.guard_timer -= dt
        for db in danger_balls:
            if distance(db.pos, player.pos) < GUARD_REPEL_RADIUS:
                repel = normalize(vec_sub(db.pos, player.pos))
                db.vel[0] = repel[0] * 10.0
                db.vel[1] = repel[1] * 10.0
                db.vel[2] = repel[2] * 10.0
    if player.guard_cooldown_timer > 0:
        player.guard_cooldown_timer -= dt

# PICKUP ORB SYSTEM (ring pickups + power-up orbs)
def apply_pickup_effect(orb):
    global MOVE_SPEED, speed_orb_timer

    if orb.orb_type == 'ring':
        game.score_player += ORB_POINTS['ring']
        trigger_banner("RING PICKUP! +%d POINTS!" % ORB_POINTS['ring'])
    elif orb.orb_type == 'speed':
        MOVE_SPEED = BASE_MOVE_SPEED * SPEED_ORB_MULT
        speed_orb_timer = SPEED_ORB_DURATION
        trigger_banner("SPEED BOOST ACTIVATED!")
    elif orb.orb_type == 'shield':
        player.invulnerable_timer = 6.0
        trigger_banner("SHIELD ACTIVE! DANGER BALLS CAN'T HURT YOU!")
    elif orb.orb_type == 'bonus':
        game.score_player += ORB_POINTS['bonus']
        trigger_banner("BONUS ORB! +%d POINTS!" % ORB_POINTS['bonus'])

def update_pickups(dt):
    global MOVE_SPEED, speed_orb_timer

    if speed_orb_timer > 0:
        speed_orb_timer -= dt
        if speed_orb_timer <= 0:
            speed_orb_timer = 0.0
            MOVE_SPEED = BASE_MOVE_SPEED
            trigger_banner("SPEED BOOST EXPIRED.")

    for orb in pickup_orbs:
        orb.pulse_phase += dt * 3.0
        if orb.active:
            if math.dist(player.pos, orb.pos) < orb.radius + ORB_CATCH_PAD:
                apply_pickup_effect(orb)
                orb.active = False
                orb.respawn_timer = ORB_RESPAWN_TIME
        else:
            orb.respawn_timer -= dt
            if orb.respawn_timer <= 0:
                orb.pos = random_pitch_position()
                orb.active = True

# PHYSICS & SIMULATION LOGIC

def update_game_physics(dt):
    if game.game_over or not game.started or game.paused:
        return

    game.match_time -= dt
    if game.match_time <= 0:
        game.match_time = 0
        game.game_over = True
        if game.score_player > game.score_ai:
            game.winner_msg = "VICTORY! BLUE TEAM WINS THE TOURNAMENT!"
        elif game.score_player < game.score_ai:
            game.winner_msg = "DEFEAT! RED TEAM TOOK THE CUP!"
        else:
            game.winner_msg = "TIE MATCH! EXTRAORDINARY TOURNAMENT!"

    if game.event_banner_timer > 0:
        game.event_banner_timer -= dt
    if game.screen_shake > 0:
        game.screen_shake = max(0.0, game.screen_shake - dt * 2.5)

    # 1. Player passive updates 
    update_player(dt)

    # 1b. Ball Guard + pickup orbs
    update_guard(dt)
    update_pickups(dt)

    # 2. Main Ball (Quaffle)
    if main_ball.carrier == 'player':
        main_ball.possession_timer += dt
        fwd = player.get_forward_vector()
        right = player.get_right_vector()
        main_ball.pos = [player.pos[0] + fwd[0] * 25 + right[0] * 10, player.pos[1] + fwd[1] * 25 + right[1] * 10, player.pos[2] + 15]
        main_ball.vel = [0, 0, 0]
    elif isinstance(main_ball.carrier, AIAgent):
        ai_fwd = get_ai_forward(main_ball.carrier)
        main_ball.pos = [main_ball.carrier.pos[0] + ai_fwd[0] * 30, main_ball.carrier.pos[1] + ai_fwd[1] * 30, main_ball.carrier.pos[2] + ai_fwd[2] * 30]
        main_ball.vel = [0, 0, 0]
    else:
        main_ball.vel[2] -= 1.8 * dt
        main_ball.pos[0] += main_ball.vel[0]
        main_ball.pos[1] += main_ball.vel[1]
        main_ball.pos[2] += main_ball.vel[2]
        main_ball.vel[0] *= 0.985
        main_ball.vel[1] *= 0.985
        main_ball.vel[2] *= 0.985

        if main_ball.pos[2] <= 18:
            main_ball.pos[2] = 18
            main_ball.vel[2] = -main_ball.vel[2] * 0.6

        if math.dist(player.pos, main_ball.pos) < 35 and main_ball.cooldown <= 0:
            main_ball.carrier = 'player'
            player.has_ball = True
            main_ball.possession_timer = 0.0
            trigger_banner("BALL CAUGHT! FLY TO THE RED HOOPS - LEFT-CLICK TO SHOOT!")

    if main_ball.cooldown > 0:
        main_ball.cooldown -= dt

    check_goal_scoring()

    # 3. Danger Balls (Bludgers) & Cheat-Mode Deflection
    for db in danger_balls:
        target_dist = distance(db.pos, player.pos)

        if game.cheat_mode and target_dist < 35:
            repel = normalize(vec_sub(db.pos, player.pos))
            db.vel[0] = repel[0] * 16.0
            db.vel[1] = repel[1] * 16.0
            db.vel[2] = repel[2] * 16.0
            trigger_banner(" GOD SHIELD DEFLECTED A DANGER BALL!")
        else:
            db.change_direction_timer -= dt
            if db.change_direction_timer <= 0:
                db.vel[0] = random.uniform(-3, 3)
                db.vel[1] = random.uniform(-3, 3)
                db.vel[2] = random.uniform(-2, 2)
                db.change_direction_timer = random.uniform(1, 3)

        db.pos[0] += db.vel[0] * dt
        db.pos[1] += db.vel[1]
        db.pos[2] += db.vel[2]
        if abs(db.pos[0]) > PITCH_WIDTH:
            db.vel[0] *= -1
        if abs(db.pos[1]) > PITCH_LENGTH:
            db.vel[1] *= -1
        if db.pos[2] < 80 or db.pos[2] > PITCH_HEIGHT_LIMIT:
            db.vel[2] *= -1

        if not game.cheat_mode and target_dist < 20 and player.invulnerable_timer <= 0:
            game.screen_shake = 1.2
            player.invulnerable_timer = 2.0
            knockback = normalize(vec_sub(player.pos, db.pos))
            player.pos = list(vec_add(player.pos, vec_mul(knockback, 60)))
            trigger_banner("HIT BY A DANGER BALL! KNOCKED OFF COURSE!")
            if main_ball.carrier == 'player':
                drop_ball()

    if player.invulnerable_timer > 0:
        player.invulnerable_timer -= dt

    # 4. Golden Snitch
    if not golden_target.is_caught:
        t = time.time() + golden_target.time_offset
        golden_target.pos[0] = math.sin(t * 0.8) * (PITCH_WIDTH - 120) + math.cos(t * 0.7) * 60
        golden_target.pos[1] = math.cos(t * 0.3) * (PITCH_LENGTH - 150) + math.sin(t * 1.2) * 80
        golden_target.pos[2] = 220 + math.sin(t * 0.8) * 140

        if not game.cheat_mode and math.dist(player.pos, golden_target.pos) < 36:
            golden_target.is_caught = True
            game.score_player += 150
            trigger_banner(" YOU CAUGHT THE GOLDEN SNITCH! INSTANT VICTORY!")
            game.game_over = True
            game.winner_msg = "GLORIOUS VICTORY! SNITCH CAPTURED BY BLUE TEAM!"

    # 5. Enemy
    update_ai_opponents(dt)

    # 6. Particle Decay
    for p in particles[:]:
        p['pos'][0] += p['vel'][0]
        p['pos'][1] += p['vel'][1]
        p['pos'][2] += p['vel'][2]
        p['life'] -= dt
        if p['life'] <= 0:
            particles.remove(p)

# INPUT HANDLING

def do_reset():
    global game
    game = GameState()
    player.reset()
    main_ball.reset()
    golden_target.reset()
    for ai in ai_opponents:
        ai.reset()
    for db in danger_balls:
        db.reset()
    for orb in pickup_orbs:
        orb.active = True
        orb.respawn_timer = 0.0
    global MOVE_SPEED, speed_orb_timer
    MOVE_SPEED = BASE_MOVE_SPEED
    speed_orb_timer = 0.0

MOVEMENT_ROTATION_KEYS = (b'w', b's', b'a', b'd', b'r', b'f', b' ',
                          b'j', b'l', b'i', b'k', b'q', b'e')

def refresh_held(table, last_event, key):
    now = time.time()
    prev = last_event.get(key)
    last_event[key] = now

    if table.get(key, 0) > now and prev is not None:
        gap = now - prev
        grace = clamp(gap * GRACE_SAFETY_MARGIN, MIN_MEASURED_GRACE, INITIAL_GRACE)
        table[key] = now + grace
    else:
        table[key] = now + INITIAL_GRACE

def keyboardListener(key, x, y):
    
    if not game.started:
        if key == b'b':
            game.started = True
        return

    if key in MOVEMENT_ROTATION_KEYS:
        refresh_held(held_keys, last_event_keys, key)

    # Camera Toggle (C)
    if key == b'c':
        game.first_person = not game.first_person

    # Ball Guard (V)
    if key == b'v':
        activate_guard()

    # Cheat Mode Toggle (G)
    if key == b'g':
        game.cheat_mode = not game.cheat_mode
        if game.cheat_mode:
            game.boost_fuel = 100.0
            trigger_banner("GOD-MODE CHEAT ACTIVATED: UNBEATABLE AUTOPILOT ENGAGED!")
        else:
            trigger_banner("MANUAL FLIGHT MODE RESTORED.")

    # Reset (0)
    if key == b'0':
        do_reset()

    #p for pause    
    if key == b'p':
        game.paused = not game.paused
        return
    # Exit (P)
    if key == b'p':
        sys.exit()
        
    if game.game_over:
        if key == b'0':
            do_reset()
        return        

def specialKeyListener(key, x, y):
    if game.game_over or game.cheat_mode:
        return
    refresh_held(held_special, last_event_special, key)

def mouseListener(button, state, x, y):
    if button == GLUT_LEFT_BUTTON and state == GLUT_DOWN:
        throw_player_ball()
    elif button == GLUT_RIGHT_BUTTON and state == GLUT_DOWN:
        game.first_person = not game.first_person

# CAMERA CONFIGURATION
def setupCamera():
    glMatrixMode(GL_PROJECTION)
    glLoadIdentity()
    gluPerspective(fovY, WINDOW_WIDTH / float(WINDOW_HEIGHT), 1.0, 5000)
    glMatrixMode(GL_MODELVIEW)
    glLoadIdentity()

    fwd = player.get_forward_vector()
    shake_x = (random.random() - 0.5) * game.screen_shake * 12.0
    shake_y = (random.random() - 0.5) * game.screen_shake * 12.0

    if game.first_person:
        cx = player.pos[0] + shake_x
        cy = player.pos[1] + shake_y
        cz = player.pos[2] + 16.5

        target_x = cx + fwd[0] * 120.0
        target_y = cy + fwd[1] * 120.0
        target_z = cz + fwd[2] * 120.0

        gluLookAt(cx, cy, cz, target_x, target_y, target_z, 0, 0, 1)
    else:
        cam_dist = 120.0
        cam_height = 42.0
        rad_yaw = math.radians(player.yaw)
        cx = player.pos[0] + math.sin(rad_yaw) * cam_dist + shake_x
        cy = player.pos[1] - math.cos(rad_yaw) * cam_dist + shake_y
        cz = player.pos[2] + cam_height

        target_x = player.pos[0] + fwd[0] * 40.0
        target_y = player.pos[1] + fwd[1] * 40.0
        target_z = player.pos[2] + fwd[2] * 20.0

        gluLookAt(cx, cy, cz, target_x, target_y, target_z, 0, 0, 1)

# HUD & UI OVERLAY
def draw_crosshair():
    """Screen-space crosshair marking the centre of the window """
    glMatrixMode(GL_PROJECTION)
    glPushMatrix()
    glLoadIdentity()
    gluOrtho2D(0, WINDOW_WIDTH, 0, WINDOW_HEIGHT)
    glMatrixMode(GL_MODELVIEW)
    glPushMatrix()
    glLoadIdentity()

    cx = WINDOW_WIDTH / 2.0
    cy = WINDOW_HEIGHT / 2.0
    glColor3f(1.0, 1.0, 1.0)
    glBegin(GL_LINES)
    glVertex3f(cx - 13, cy, 0)
    glVertex3f(cx - 5, cy, 0)
    glVertex3f(cx + 5, cy, 0)
    glVertex3f(cx + 13, cy, 0)
    glVertex3f(cx, cy - 13, 0)
    glVertex3f(cx, cy - 5, 0)
    glVertex3f(cx, cy + 5, 0)
    glVertex3f(cx, cy + 13, 0)
    glEnd()

    glPopMatrix()
    glMatrixMode(GL_PROJECTION)
    glPopMatrix()
    glMatrixMode(GL_MODELVIEW)

MAP_W = 150.0
MAP_H = 240.0
MAP_X = WINDOW_WIDTH - MAP_W - 20.0   
MAP_Y = 70.0                          

def map_point(wx, wy):
    """World (x, y) -> minimap screen (x, y). +Y (the red end) is drawn up."""
    mx = MAP_X + MAP_W / 2.0 + (wx / PITCH_WIDTH) * (MAP_W / 2.0)
    my = MAP_Y + MAP_H / 2.0 + (wy / PITCH_LENGTH) * (MAP_H / 2.0)
    return mx, my

def map_dot(size, color, wx, wy):
    glPointSize(size)
    glColor3f(color[0], color[1], color[2])
    glBegin(GL_POINTS)
    mx, my = map_point(wx, wy)
    glVertex3f(mx, my, 0)
    glEnd()

def draw_minimap():
    
    glMatrixMode(GL_PROJECTION)
    glPushMatrix()
    glLoadIdentity()
    gluOrtho2D(0, WINDOW_WIDTH, 0, WINDOW_HEIGHT)
    glMatrixMode(GL_MODELVIEW)
    glPushMatrix()
    glLoadIdentity()

    glColor3f(0.10, 0.24, 0.14)
    glBegin(GL_QUADS)
    glVertex3f(MAP_X, MAP_Y, 0)
    glVertex3f(MAP_X + MAP_W, MAP_Y, 0)
    glVertex3f(MAP_X + MAP_W, MAP_Y + MAP_H, 0)
    glVertex3f(MAP_X, MAP_Y + MAP_H, 0)
    glEnd()

    glColor3f(0.85, 0.85, 0.85)
    glBegin(GL_LINES)
    glVertex3f(MAP_X, MAP_Y, 0)
    glVertex3f(MAP_X + MAP_W, MAP_Y, 0)
    glVertex3f(MAP_X + MAP_W, MAP_Y, 0)
    glVertex3f(MAP_X + MAP_W, MAP_Y + MAP_H, 0)
    glVertex3f(MAP_X + MAP_W, MAP_Y + MAP_H, 0)
    glVertex3f(MAP_X, MAP_Y + MAP_H, 0)
    glVertex3f(MAP_X, MAP_Y + MAP_H, 0)
    glVertex3f(MAP_X, MAP_Y, 0)
    glVertex3f(MAP_X, MAP_Y + MAP_H / 2, 0)
    glVertex3f(MAP_X + MAP_W, MAP_Y + MAP_H / 2, 0)
    glEnd()

    for gx, gy, gz in GOAL_POSITIONS_RED:
        map_dot(5, (1.0, 0.3, 0.25), gx, gy)      
    for gx, gy, gz in GOAL_POSITIONS_BLUE:
        map_dot(5, (0.35, 0.65, 1.0), gx, gy)     
    for ai in ai_opponents:
        map_dot(6, (0.9, 0.2, 0.2), ai.pos[0], ai.pos[1])
    for db in danger_balls:
        map_dot(5, (0.05, 0.05, 0.05), db.pos[0], db.pos[1])
    map_dot(8, (0.95, 0.45, 0.15), main_ball.pos[0], main_ball.pos[1])
    if not golden_target.is_caught:
        map_dot(9, (1.0, 0.9, 0.0), golden_target.pos[0], golden_target.pos[1])

  
    px, py = map_point(player.pos[0], player.pos[1])
    fwd = player.get_forward_vector()
    glColor3f(1.0, 1.0, 1.0)
    glPointSize(9)
    glBegin(GL_POINTS)
    glVertex3f(px, py, 0)
    glEnd()
    glBegin(GL_LINES)
    glVertex3f(px, py, 0)
    glVertex3f(px + fwd[0] * 18, py + fwd[1] * 18, 0)
    glEnd()

    glPopMatrix()
    glMatrixMode(GL_PROJECTION)
    glPopMatrix()
    glMatrixMode(GL_MODELVIEW)

def draw_panel(x, y, w, h):
    """Solid backing box so overlay text stays readable over the sky."""
    glColor3f(0.06, 0.09, 0.16)
    glMatrixMode(GL_PROJECTION)
    glPushMatrix()
    glLoadIdentity()
    gluOrtho2D(0, WINDOW_WIDTH, 0, WINDOW_HEIGHT)
    glMatrixMode(GL_MODELVIEW)
    glPushMatrix()
    glLoadIdentity()
    glBegin(GL_QUADS)
    glVertex3f(x, y, 0)
    glVertex3f(x + w, y, 0)
    glVertex3f(x + w, y + h, 0)
    glVertex3f(x, y + h, 0)
    glEnd()
    glColor3f(0.95, 0.8, 0.2)
    glBegin(GL_LINES)
    glVertex3f(x, y, 0);         glVertex3f(x + w, y, 0)
    glVertex3f(x + w, y, 0);     glVertex3f(x + w, y + h, 0)
    glVertex3f(x + w, y + h, 0); glVertex3f(x, y + h, 0)
    glVertex3f(x, y + h, 0);     glVertex3f(x, y, 0)
    glEnd()
    glPopMatrix()
    glMatrixMode(GL_PROJECTION)
    glPopMatrix()
    glMatrixMode(GL_MODELVIEW)

def draw_title_screen():
    cx = WINDOW_WIDTH // 2
    draw_panel(cx - 340, WINDOW_HEIGHT // 2 - 200, 680, 400)

    draw_text(cx - 250, WINDOW_HEIGHT // 2 + 150, "3D MAGICAL BROOMSTICK TOURNAMENT",
              color=(1.0, 0.85, 0.1))
    draw_text(cx - 300, WINDOW_HEIGHT // 2 + 105, "HOW TO WIN",
              color=(0.4, 0.85, 1.0))
    draw_text(cx - 300, WINDOW_HEIGHT // 2 + 75,
              "Catch the GOLD SNITCH  ->  +150 and instant win", color=(1, 1, 1))
    draw_text(cx - 300, WINDOW_HEIGHT // 2 + 50,
              "Or throw the ORANGE BALL through the RED hoops  ->  +10 each", color=(1, 1, 1))
    draw_text(cx - 300, WINDOW_HEIGHT // 2 + 25,
              "You fly for the BLUE team. 3 minutes on the clock.", color=(1, 1, 1))

    draw_text(cx - 300, WINDOW_HEIGHT // 2 - 15, "FLYING",
              color=(0.4, 0.85, 1.0))
    draw_text(cx - 300, WINDOW_HEIGHT // 2 - 45,
              "W builds throttle (it stays on) | S brakes | Z full stop", color=(1, 1, 1))
    draw_text(cx - 300, WINDOW_HEIGHT // 2 - 70,
              "J/L turn | I/K pitch | R/F climb & dive | SPACE boost", color=(1, 1, 1))
    draw_text(cx - 300, WINDOW_HEIGHT // 2 - 95,
              "X shoots. Fly INTO the ball to catch it. Watch the radar.", color=(1, 1, 1))
    draw_text(cx - 300, WINDOW_HEIGHT // 2 - 125,
              "P pauses | C changes camera | 0 restarts | ESC quits", color=(0.8, 0.8, 0.8))

    draw_text(cx - 160, WINDOW_HEIGHT // 2 - 175, "PRESS B KEY TO BEGIN",
              color=(1.0, 0.9, 0.2))

def draw_pause_screen():
    cx = WINDOW_WIDTH // 2
    draw_panel(cx - 200, WINDOW_HEIGHT // 2 - 60, 400, 120)
    draw_text(cx - 45, WINDOW_HEIGHT // 2 + 20, "PAUSED", color=(1.0, 0.9, 0.2))
    draw_text(cx - 150, WINDOW_HEIGHT // 2 - 20, "Press P to resume, 0 to restart",
              color=(1, 1, 1))

def draw_hud():
    time_min = int(game.match_time) // 60
    time_sec = int(game.match_time) % 60

    draw_text(15, WINDOW_HEIGHT - 25, f"BLUE TEAM (YOU): {game.score_player}", font=GLUT_BITMAP_HELVETICA_18, color=(0.35, 0.75, 1.0))
    cam_str = "FIRST PERSON" if game.first_person else "THIRD PERSON"
    mode_str = "GOD-MODE AUTOPILOT" if game.cheat_mode else "MANUAL FLIGHT"
    boosting = ""
   

    dist_ball = math.dist(player.pos, main_ball.pos)
    dist_snitch = math.dist(player.pos, golden_target.pos)
    ball_status = "HELD BY YOU!" if main_ball.carrier == 'player' else f"{int(dist_ball)}m away"
    snitch_status = "CAUGHT!" if golden_target.is_caught else f"{int(dist_snitch)}m away"
    draw_text(15, WINDOW_HEIGHT - 75, f"Main Ball: {ball_status}  |  Snitch: {snitch_status}", font=GLUT_BITMAP_HELVETICA_18, color=(1.0, 0.85, 0.2))

    draw_text(WINDOW_WIDTH // 2 - 50, WINDOW_HEIGHT - 25, f"TIME: {time_min:02d}:{time_sec:02d}", font=GLUT_BITMAP_HELVETICA_18, color=(1.0, 0.85, 0.0))

    draw_text(WINDOW_WIDTH - 220, WINDOW_HEIGHT - 25, f"RED TEAM (AI): {game.score_ai}", font=GLUT_BITMAP_HELVETICA_18, color=(1.0, 0.25, 0.25))

    if game.event_banner_timer > 0:
        draw_text(WINDOW_WIDTH // 2 - 280, WINDOW_HEIGHT - 130, game.event_banner, font=GLUT_BITMAP_HELVETICA_18, color=(1.0, 0.9, 0.1))

    if game.game_over:
        draw_text(WINDOW_WIDTH // 2 - 270, WINDOW_HEIGHT // 2 + 30, game.winner_msg, font=GLUT_BITMAP_HELVETICA_18, color=(1.0, 0.9, 0.2))
        draw_text(WINDOW_WIDTH // 2 - 130, WINDOW_HEIGHT // 2 - 15, "Press '0' to Restart Match", font=GLUT_BITMAP_HELVETICA_18, color=(1.0, 1.0, 1.0))

    draw_text(15, 40, "W/S Throttle Up/Down | Z Full Stop | J/L Turn | I/K Pitch | A/D Strafe | R/F Climb/Dive | Q/E Roll", font=GLUT_BITMAP_HELVETICA_18, color=(0.88, 0.88, 0.88))
    if player.guard_timer > 0:
        guard_str = "ACTIVE %ds" % int(player.guard_timer + 1)
    elif player.guard_cooldown_timer > 0:
        guard_str = "cd %ds" % int(player.guard_cooldown_timer + 1)
    else:
        guard_str = "READY"
    draw_text(15, 15, "X or LEFT-CLICK Shoot | V Ball Guard (%s) | SPACE Boost | C Camera | G Cheat | P Pause | 0 Reset | ESC Quit" % guard_str, font=GLUT_BITMAP_HELVETICA_18, color=(0.88, 0.88, 0.88))

# MAIN DISPLAY LOOP & ENTRY POINT
def showScreen():
    glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
    glViewport(0, 0, WINDOW_WIDTH, WINDOW_HEIGHT)
    setupCamera()

    draw_stadium()
    draw_entities()

    if not game.started:
        draw_title_screen()
    else:
        draw_crosshair()
        draw_minimap()
        draw_hud()
        if game.paused:
            draw_pause_screen()

    glutSwapBuffers()

def idle():
    global last_frame_time
    now = time.time()
    dt = min(0.05, now - last_frame_time)
    last_frame_time = now

    update_game_physics(dt)
    glutPostRedisplay()

def main():
    global last_frame_time
    glutInit()
    glutInitDisplayMode(GLUT_DOUBLE | GLUT_RGB | GLUT_DEPTH)
    glutInitWindowSize(WINDOW_WIDTH, WINDOW_HEIGHT)
    glutInitWindowPosition(50, 50)
    glutCreateWindow(b"3D Magical Broomstick Tournament - Version 1")

    glClearColor(0.42, 0.65, 0.92, 1.0)

    last_frame_time = time.time()

    glutDisplayFunc(showScreen)
    glutKeyboardFunc(keyboardListener)
    glutSpecialFunc(specialKeyListener)
    glutMouseFunc(mouseListener)
    glutIdleFunc(idle)

    glutMainLoop()

if __name__ == "__main__":
    main()