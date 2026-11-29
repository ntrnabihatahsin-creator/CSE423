from OpenGL.GL import *      # Core OpenGL functions
from OpenGL.GLUT import *    # GLUT library for window and input handling
from OpenGL.GLU import *     # OpenGL Utility library
import math
import time
import random


# ===== Global Variables =====
WINDOW_WIDTH, WINDOW_HEIGHT = 400, 700

catch_speed= 200
catchY=25
catchX=WINDOW_WIDTH/2
c_width=60
c_height=20

diamond_size= 10
speed= 100
ac= 4
di_c=[(1,.4,.6),(.5,1,0),(1,0,1),(0,1,1),(0,0,0)]
diamond_color=random.choice(di_c)
d_x= 0
d_y=0
score=0
cheat= False
over=False
t= time.time()

cross={'x':360, 'y':650, 'w': 30, 'h':40}
arrow={'x':0, 'y':650, 'w': 30, 'h':40}
play={'x':180, 'y':650, 'w': 30, 'h':40}
pause={'x':190, 'y':650, 'w': 30, 'h':40}
still= False
p=True


def draw_point(x, y, c):
    glPointSize(3)
    glColor3f(*c)
    glBegin(GL_POINTS)
    glVertex2f(x, y)
    glEnd()

def convert_coordinate(x, y):
    a = x 
    b = WINDOW_HEIGHT - y
    return a, b

def zone(dx, dy, x1, y1, x2, y2):
    dx= x2 - x1
    dy= y2 - y1
    if abs(dx) < abs(dy):
        if dx >=0 and dy >=0:
            return 1
        elif dx <=0 and dy >=0:
            return 2
        elif dx <=0 and dy <=0:
            return 5
        elif dx >=0 and dy <=0:
            return 6
    else:
        if dx >=0 and dy >=0:
            return 0
        elif dx <=0 and dy >=0:
            return 3
        elif dx <=0 and dy <=0:
            return 4
        elif dx >=0 and dy <=0:
            return 7

def mlp(x1, x2, y1, y2, c, z):
    x1= int(round(x1))
    y1= int(round(y1))
    x2= int(round(x2))
    y2= int(round(y2))
    dx= x2 - x1
    dy= y2 - y1
    d_init= (2 * dy) - dx
    d_NE= (2 * dy) - (2 * dx)
    d_E = 2 * dy
    yk= y1
    for i in range(x1, x2+1):
        a,b= returnZone0(i, yk, z)
        draw_point(a, b, c)
        if d_init<=0 :
            d_init=d_init+d_E
        else:
            d_init= d_init+d_NE
            yk= yk+1

def newZone0( xk, yk, z):
    if z==0:
        return (xk,yk)
    elif z==1:
        return (yk,xk)
    elif z==2:
        return (yk,-xk)
    elif z==3:
        return (-xk,yk)
    elif z==4:
        return (-xk,-yk)
    elif z==5:
        return (-yk,-xk)
    elif z==6:
        return (-yk,xk)
    elif z==7:
        return (xk,-yk)

def returnZone0(xk, yk, z):
    if z==0:
        return (xk,yk)
    elif z==1:
        return (yk,xk)
    elif z==2:
        return (-yk,xk)
    elif z==3:
        return (-xk,yk)
    elif z==4:
        return (-xk,-yk)
    elif z==5:
        return (-yk,-xk)
    elif z==6:
        return (yk,-xk)
    elif z==7:
        return (xk,-yk)
    

def eightWay(x1, y1, x2, y2, color):
    x1= int(round(x1))
    y1= int(round(y1))
    x2= int(round(x2))
    y2= int(round(y2))
    if (x1==x2) and (y1==y2):
        draw_point(x1, y1, color)
    z= zone(0, 0, x1, y1, x2, y2)
    x0, y0= newZone0(x1,y1,z)
    x3, y3= newZone0(x2, y2, z)
    mlp(x0, x3, y0, y3, color, z)


def draw_shapes_c(x, y, h, w, cl):
    #catcher
    a= (x-w/2, y+h)
    b= (x+w/2, y+h)
    c= (x-w/4, y)
    d=(x+w/4, y)
    eightWay(a[0], a[1], b[0], b[1], cl)
    eightWay(b[0], b[1], d[0], d[1], cl)
    eightWay(d[0], d[1], c[0], c[1], cl)
    eightWay(a[0], a[1], c[0], c[1], cl)

def draw_shapes_d(x, y, s, cl):
    # diamond
    e= (x, y+s)
    f=(x+s, y)
    g=(x, y-s)
    l=(x-s, y)
    eightWay(e[0], e[1], f[0], f[1], cl)
    eightWay(f[0], f[1], g[0], g[1], cl)
    eightWay(g[0], g[1], l[0], l[1], cl)
    eightWay(l[0], l[1], e[0], e[1], cl)
    
def button_arrow():
    color=(0, 0, 1)
    eightWay(0, 670, 20, 700, color)
    eightWay(0, 670, 20, 660, color)
    eightWay(0, 670, 20, 680, color)

def button_cross():
    c=(1,0,0)
    eightWay(360,650,400,700,c)
    eightWay(360,700,400,650,c)

def button_p():
    c=(1,1,0)
    global p
    if still and p:
        eightWay(180,650,180,700,c)
        eightWay(180,650,210,680,c)
        eightWay(210,680,180,700,c)
    else:
        eightWay(190,650,190,700,c)
        eightWay(210,650,210,700,c)

def diamond():
    global d_x, d_y, diamond_color
    d_x= random.randint(diamond_size+20, WINDOW_WIDTH-diamond_size-20)
    d_y= WINDOW_HEIGHT- 50
    diamond_color= random.choice(di_c)
diamond()

def keyboard_listener(key, x, y):
    global cheat
    count=0
    if key == b'c': 
        count+=1
        if(count%2==1):
            cheat=not cheat
            print("Cheat mode: On")
        else:
            print("Cheat mode: Off")
    glutPostRedisplay()


def special_key_listener(key, x, y):
    global catchX
    if still or cheat or over:
        return
    if key == GLUT_KEY_RIGHT:
        catchX += 10
    elif key == GLUT_KEY_LEFT:
        catchX -= 10
    d= min((WINDOW_WIDTH-c_width/2), catchX)
    catchX= max(c_width/2, d)
    glutPostRedisplay()


def mouse_listener(button, state, x, y):
    global score, over, still, speed, catchX
    if button == GLUT_LEFT_BUTTON and state == GLUT_DOWN:
        ax, ay = convert_coordinate(x, y)
        if play['x']<= ax <= play['x']+play['w'] and play['y']<= ay <= play['y']+play['h']:
            if not over:
                still= not still  
        elif arrow['x']<= ax <= arrow['x']+arrow['w'] and arrow['y']<= ay <= arrow['y']+play['h']:
            speed=100
            over= False
            score=0
            catchX= WINDOW_HEIGHT/2
            still= False
            diamond()
            print("starting over")
        elif cross['x']<= ax <= cross['x']+cross['w'] and cross['y']<= ay <= cross['y']+cross['h']:    
            print(f" Goodbye! final score:{score}")
            glutLeaveMainLoop()


# ===== Projection Setup =====
def setup_projection():
    """Defines a 2D orthographic coordinate system."""
    glViewport(0, 0, WINDOW_WIDTH, WINDOW_HEIGHT)
    glMatrixMode(GL_PROJECTION)
    glLoadIdentity()
    glOrtho(0, 400, 0, 700, 0, 1)
    glMatrixMode(GL_MODELVIEW)


# ===== Display & Animation =====
def display():
    glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
    glLoadIdentity()
    setup_projection()
    color=( 1,0,0)
    draw_shapes_c(catchX, catchY, c_height, c_width, color )
    if not over:
        draw_shapes_d(d_x, d_y, diamond_size, diamond_color)
    button_arrow()
    button_cross()
    button_p()
    glutSwapBuffers()


def animate():
    global t, d_y, speed, score, over, catchX

    newTime= time.time()
    r= min(newTime-t, .08)
    t= newTime
    if not still and not over:
        if cheat:
            resulation= catch_speed*r
            wd= d_x- catchX
            if abs(wd)<= resulation:
                catchX= d_x
            else:
                if wd<=0:
                    catchX= catchX-resulation
                else:
                     catchX= catchX+resulation
            de=min(WINDOW_WIDTH-c_width/2, catchX)         
            catchX= max(c_width/2,de)  
        d_y=d_y- speed*r   
        speed= speed+(ac*r)    
        a, b, c, d= (d_x-diamond_size, d_y-diamond_size, diamond_size*1.5, diamond_size*1.5)
        e, f, g, h= ( catchX-c_width/2, catchY, c_width, c_height)
        collision= (e< a+c and e+g> a and f< b+d and f+h> b)
        if collision:
            score=score+1
            diamond()
            print(f"Score: {score}")
        elif d_y-diamond_size<=0:
            over= True
            print("Game over! final score:{score}")
    glutPostRedisplay()


# ===== Main Function =====
def main():
    glutInit()
    glutInitDisplayMode(GLUT_RGBA)
    glutInitWindowSize(WINDOW_WIDTH, WINDOW_HEIGHT)
    glutInitWindowPosition(100, 100)
    glutCreateWindow(b"Catch the diamonds")

    # Register callback functions
    glutDisplayFunc(display)
    glutIdleFunc(animate)
    glutKeyboardFunc(keyboard_listener)
    glutSpecialFunc(special_key_listener)
    glutMouseFunc(mouse_listener)

    glutMainLoop()


# ===== Entry Point =====
if __name__ == "__main__":
    main()
