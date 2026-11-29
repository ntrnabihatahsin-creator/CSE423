from OpenGL.GL import *
from OpenGL.GLUT import *
from OpenGL.GLU import *
import math
import random
import time
# Camera-related variables
camera_pos = (0,500,500)
mode= "3rd"
cam_hg= 500
cam_orbit= 500
cam_x=0
cam_y=1
angle=0

tme=0
r_t=time.time()

fovY = 120  # Field of view
GRID_LENGTH = 600  # Length of grid lines
floor = 200
wall = 100
lives =5
score=0
miss=0
action = "fire"
direction = 0
g_x = 0
g_y = 0
p_x= 0
p_y=1
gun_speed = 3
gun_a= 0
game= False
bullet=[]
sped = 300
b_act= "fire"
enmy= 5
e_sped = 200
en=[]
en_act = "spawn"
en_rad=50
ent_rad=50
cheat= False
auto= False
cheat_count=0
cheat_sped= 3

def draw_text(x, y, text, font=GLUT_BITMAP_HELVETICA_18):
    glColor3f(1,1,1)
    glMatrixMode(GL_PROJECTION)
    glPushMatrix()
    glLoadIdentity()

    gluOrtho2D(0, 1000, 0, 800)  # left, right, bottom, top

    
    glMatrixMode(GL_MODELVIEW)
    glPushMatrix()
    glLoadIdentity()
    
    # Draw text at (x, y) in screen coordinates
    glRasterPos2f(x, y)
    for ch in text:
        glutBitmapCharacter(font, ord(ch))
    
    # Restore original projection and modelview matrices
    glPopMatrix()
    glMatrixMode(GL_PROJECTION)
    glPopMatrix()
    glMatrixMode(GL_MODELVIEW)


def draw_shapes():
    global action
    global direction
    global g_x, g_y, gun_a
    if action == "rotate":
        if game:
            return
        gun_a += gun_speed * direction
        gun_a = gun_a%360
        action="fire"
        return
    
    if action == "move" :
        if game:
            return
        if direction == 1:
            y = gun_speed*p_y
            x= gun_speed*p_x
        elif direction == 0:
            y = -gun_speed*p_y
            x= -gun_speed*p_x
        m=-GRID_LENGTH+30    
        g_x=max(m, min(GRID_LENGTH-30, g_x+x))
        g_y=max(m, min(GRID_LENGTH-30, g_y+y))
        action="fire"
        return
        
    if action == "fire":
            glPushMatrix()
            glTranslatef(g_x, g_y, 0)
            glRotatef(gun_a, 0, 0, 1)
            if game:
                glRotatef(90, 1, 0, 0)
                glTranslatef(0, 0, -30)
    
            glPushMatrix()
            glColor3f(0, 0.66, 0.44)
            glTranslatef(0, 0, 60)
            gluSphere(gluNewQuadric(), 15, 10, 10) 
            glPopMatrix()
    
            glPushMatrix()
            glColor3f(1, 1, 1)
            glTranslatef( 0, 0, 20)
            glScalef(0.9, 0.9 , 1.2)
            glutSolidCube(30)
            glPopMatrix()
    
            glColor3f(1,0.3,0.7)
            glPushMatrix()
            glTranslatef(10, 0, 0)
            gluCylinder(gluNewQuadric(), 7, 7, 20, 7, 7)
            glPopMatrix()
    
            glPushMatrix()
            glTranslatef(-10, 0, 0)
            gluCylinder(gluNewQuadric(), 7, 7, 20, 7, 7)
            glPopMatrix()
    
            glPushMatrix()
            glColor3f(0.4,0.4,0.4)
            glTranslatef(0, 15, 40)
            glRotatef(-90, 1, 0, 0)
            gluCylinder(gluNewQuadric(), 6, 5, 40, 9, 9)
            glPopMatrix()
    
            glPushMatrix()
            glColor3f( 0.6, 0.6, 0.6)
            glTranslate(0, 9, 40)
            glScalef(0.4, 0.4, 0.4)
            glutSolidCube(11)
            glPopMatrix()
    
            glPopMatrix() 

def Bullets():
    global bullet
    global miss
    global b_act,r_t
    
    if b_act == "holt":
        if game:
            return
        x1=g_x + 50 * p_x
        y1= g_y + 50 * p_y
        z1= 50
        bullet.append({'x':x1, 'y':y1, 'z':z1, 'dx': p_x, 'dy': p_y})
        return
    if b_act == "fire":
        for i in bullet:
            glPushMatrix()
            glColor3f(.88,.88,.88)
            glTranslatef(i['x'],i['y'],i['z'])
            glutSolidCube(13)
            glPopMatrix()
        return
    if b_act == "reload":
        curr= time.time()
        d=min(curr-r_t, 0.1)
        r=[]
        for i in bullet:
            a = sped* d *i['dx']
            i['x']+=a
            b = sped* d *i['dy']
            i['y']+=b
            if(abs(i['x'])>GRID_LENGTH) or (abs(i['y'])>GRID_LENGTH):
                if not cheat:
                    miss = miss+1
                continue
            r.append(i)
        bullet.clear()
        for j in r:
            bullet.append(j)
        return

def enemy():
    global en, en_act
    global cheat, game, r_t
    global bullet, lives, score
    if en_act == "attack":
        for i in en:
            d= i['d']
            glPushMatrix()
            glColor3f(0.3,0.3,0.3)
            glTranslatef(i['x'], i['y'], 25*d)
            gluSphere(gluNewQuadric(), 23*d, 12, 12)
            glColor3f(0.5,0.3,0.89)
            glTranslatef(0, 0, 23*d)
            gluSphere(gluNewQuadric(), 13*d, 10, 10)
            glPopMatrix()
        return
    if en_act == "colide":
        r_bu=[]
        for i in bullet:
            k=False
            for j in en:
                diff= math.sqrt((i['x']-j['x'])**2+(i['y']-j['y'])**2)
                if diff< en_rad:
                    score += 1
                    j['x'] = random.randint(-GRID_LENGTH+60, GRID_LENGTH-60)
                    j['y'] = random.randint(-GRID_LENGTH+60, GRID_LENGTH-60)
                    k= True
                    break
            if not k:
                r_bu.append(i)
        bullet.clear()
        for i in r_bu:
            bullet.append(i)
        return
    if en_act== "reload":
        curr=time.time()
        d=min(curr-r_t, 0.1)
        for i in en:
            i['d']+= 0.5*d*i['f']
            if i['d']>1.5:
                i['f']=-1
            elif i['d']<0.6:
                i['f']=1
            px=g_x-i['x']
            py=g_y-i['y']
            sod=math.sqrt(px*px + py*py)
            if sod>1:
                i['x'] +=e_sped* d* px/sod
                i['y'] +=e_sped* d* py/sod
            if sod< ent_rad:
                if not cheat:
                    lives-=1
                i['x']=random.randint(-GRID_LENGTH+60, GRID_LENGTH-60)
                i['y']=random.randint(-GRID_LENGTH+60, GRID_LENGTH-60)
                if not cheat and lives<=0:
                    game = True
        return
    if en_act=="spawn":
        en=[]
        for i in range(enmy):
            a= random.randint(-GRID_LENGTH+60, GRID_LENGTH-60)
            b=random.randint(-GRID_LENGTH+60, GRID_LENGTH-60)
            en.append({'x':a,'y':b,'d':1,'f':1})
        return
    

def reset():
    global lives, score, miss, bullet, cheat, auto, en_act, g_x, g_y, p_x, p_y, gun_a, r_t,game
    lives=5
    score=0
    miss=0
    game= False
    cheat=False
    auto=False
    g_x,g_y=0,0
    p_x, p_y=0,1
    bullet=[]
    r_t=time.time()
    en_act="spawn"
    enemy()
def cheat_mode():
    global g_y,g_x, p_x, p_y, gun_a, cheat, b_act
    if not cheat:
        return
    s= 0.07
    x=p_x-s*p_y
    y=p_y-s*p_x
    dd=math.sqrt((x*x)+(y*y))
    if dd!=0:
        p_x=x/dd
        p_y=y/dd
    gun_a=(gun_a+3)%360
    for i in en:
        a=i['x']-g_x
        b= i['y']-g_y
        ww=math.sqrt(a*a+b*b)
        if ww>0:
            dp=p_x*(a/ww)+p_y*(b/ww)
            if dp>0.99:
                b_act="fire"
                Bullets()
                break
def keyboardListener(key, x, y):
    global cheat, auto, action, direction, cheat_count
    # # Move forward (W key)
    if key == b'w':  
        action="move"
        direction=1
        draw_shapes()
    # # Move backward (S key)
    if key == b's':
        action="move"
        direction=0
        draw_shapes()
    # # Rotate gun left (A key)
    if key == b'a':
        action="rotate"
        direction=1
        draw_shapes()
    # # Rotate gun right (D key)
    if key == b'd':
        action="rotate"
        direction=-1
        draw_shapes()
    # # Toggle cheat mode (C key)
    if key == b'c':
        cheat_count+=1
        if cheat_count%2==1:
            cheat=not cheat
            if not cheat:
                auto=False
        else:
            cheat= False
    # # Reset the game if R key is pressed
    if key == b'r':
        reset()
    glutPostRedisplay()

def specialKeyListener(key, x1, y1):
   
    global camera_pos, cam_hg, cam_x, cam_y
    # Move camera up (UP arrow key)
    if key == GLUT_KEY_UP:
        cam_hg=max(50, min(1000,cam_hg+15))

    # # Move camera down (DOWN arrow key)
    if key == GLUT_KEY_DOWN:
        cam_hg=max(50, min(1000,cam_hg-15))
        
    # moving camera left (LEFT arrow key)
    step=0.05
    if key == GLUT_KEY_LEFT:
        x = cam_x-step*cam_y  # Small angle decrement for smooth movement
        y = cam_y+step*cam_x
        dd=math.sqrt(x*x+y*y)
        cam_x=(x/dd)*cam_orbit
        cam_y=(y/dd)*cam_orbit
    # moving camera right (RIGHT arrow key)
    if key == GLUT_KEY_RIGHT:
        x = cam_x+step*cam_y  # Small angle decrement for smooth movement
        y = cam_y-step*cam_x
        dd=math.sqrt(x*x+y*y)
        cam_x=(x/dd)*cam_orbit
        cam_y=(y/dd)*cam_orbit# Small angle increment for smooth movement

    camera_pos = (cam_x, cam_y, cam_hg)
    glutPostRedisplay()

def mouseListener(button, state, x, y):
    global b_act, mode
        # # Left mouse button fires a bullet
    if button == GLUT_LEFT_BUTTON and state == GLUT_DOWN:
        b_act="holt"
        Bullets()
        # # Right mouse button toggles camera tracking mode
    if button == GLUT_RIGHT_BUTTON and state == GLUT_DOWN:
        if mode == "3rd":
           mode="1st"
        else :
            mode="3rd"
    glutPostRedisplay()
    
def setupCamera():
   
    glMatrixMode(GL_PROJECTION)  # Switch to projection matrix mode
    glLoadIdentity()  # Reset the projection matrix
    # Set up a perspective projection (field of view, aspect ratio, near clip, far clip)
    gluPerspective(fovY, 1.25, 0.1, 1500) # Think why aspect ration is 1.25?
    glMatrixMode(GL_MODELVIEW)  # Switch to model-view matrix mode
    glLoadIdentity()  # Reset the model-view matrix

    if mode=="1st":
        e_x=g_x-25*p_x
        e_y=g_y-25*p_y
        e_z=60
        x= g_x+150*p_x
        y=g_y+150*p_y
        z= 60
        gluLookAt(e_x,e_y,e_z,x,y,z,0,0,1)
    else:
        x1,y1,z1=camera_pos
        gluLookAt(x1, y1,z1,0,0,0,0,0,1)


def idle():
    global game, en_act, b_act, r_t, cheat, lives, miss
    current= time.time()
    d_t=current-r_t
    d_t=min(d_t,0.1)
    if not game:
        b_act="reload"
        Bullets()
        en_act="reload"
        enemy()
        en_act="colide"
        enemy()
        cheat_mode()
    if not cheat and (lives <=0 or miss>=10):
        game = True
    r_t=time.time()
    glutPostRedisplay()


def showScreen():
    global action, en_act, b_act
    # Clear color and depth buffers
    glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
    glLoadIdentity()  # Reset modelview matrix
    glViewport(0, 0, 1000, 800)  # Set viewport size

    setupCamera()  # Configure camera perspective

    # Draw the grid (game floor)
    diff = 2*GRID_LENGTH
    avg= int(diff/floor)
    for i in range (avg):
        for j in range (avg):
            glPushMatrix()
            if( i+ j) % 2 == 0:
                glColor3f( 1, 1, 0)
            else:
                glColor3f(0, 0, 1)
            glTranslatef((-GRID_LENGTH+i* floor), (-GRID_LENGTH+j* floor), 0)
            glBegin(GL_QUADS)
            glVertex3f(0, 0, 0)
            glVertex3f(floor, 0, 0)
            glVertex3f(floor, floor, 0)
            glVertex3f(0, floor, 0)
            glEnd()
            glPopMatrix()
    t= GRID_LENGTH
    w= wall
    glColor3f(0, 1, 1)
    for a in range (4):
        if (a == 0):
            x1 = -t
            x2 = t
            y1 = -t
            y2= -t
        elif (a == 1):
            x1 = -t
            x2 = t
            y1 = t
            y2= t
        elif (a == 2):
            x1 = -t
            x2 = -t
            y1 = -t
            y2= t
        else:
            x1 = t
            x2 = t
            y1 = -t
            y2= t 
        glBegin(GL_QUADS)
        glVertex3f(x1, y1, 0)
        glVertex3f(x2, y2, 0)
        glVertex3f(x2, y2, w)
        glVertex3f(x1, y1, w)
        glEnd()
    # Display game info text at a fixed screen position
    draw_text(10, 770, f"Player life Remaining:{lives}")
    draw_text(10, 740, f"Score:{score}")
    draw_text(10, 710, f"Player bullets missed:{miss}")
    action="fire"
    draw_shapes()
    en_act="attack"
    enemy()
    b_act="fire"
    Bullets()
    if game:
        draw_text(400,400, "Game Over")
    # Swap buffers for smooth rendering (double buffering)
    glutSwapBuffers()


# Main function to set up OpenGL window and loop
def main():
    glutInit()
    glutInitDisplayMode(GLUT_DOUBLE | GLUT_RGB | GLUT_DEPTH)  # Double buffering, RGB color, depth test
    glutInitWindowSize(1000, 800)  # Window size
    glutInitWindowPosition(0, 0)  # Window position
    wind = glutCreateWindow(b"3D OpenGL Intro")  # Create the window

    glutDisplayFunc(showScreen)  # Register display function
    glutKeyboardFunc(keyboardListener)  # Register keyboard listener
    glutSpecialFunc(specialKeyListener)
    glutMouseFunc(mouseListener)
    glutIdleFunc(idle)  # Register the idle function to move the bullet automatically
    en_act_init="spawn"
    global en_act
    en_act=en_act_init
    enemy()
    glutMainLoop()  # Enter the GLUT main loop

if __name__ == "__main__":
    main()