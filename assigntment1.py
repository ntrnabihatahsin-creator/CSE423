from OpenGL.GL import *    
from OpenGL.GLUT import *    
from OpenGL.GLU import *     
import math
import random

WINDOW_WIDTH, WINDOW_HEIGHT = 800, 800
speed = 6
rain_direction=0
dark=(0.0, 0.0, 0.0)
light=(1, 1, 1)
r, g, b= dark
t_r, t_g, t_b= dark
step= .01
drops = []
for h in range(500):
    ax= random.randint(-500, 500)
    ay= random.randint(-500, 500)
    drops.append([ax,ay])

def draw_housse():
    glBegin(GL_TRIANGLES)
    glColor3f(.75, .0, .20)
    glVertex2d(-150, 60)
    glVertex2d(150, 60)
    glVertex2d(0, 175)
    glEnd()

    glBegin(GL_TRIANGLES)
    glColor3f(.67, .70, .20)
    glVertex2d(-130, -130)
    glVertex2d(130, -130)
    glVertex2d(130, 60)
    glVertex2d(-130, -130)
    glVertex2d(130, 60)
    glVertex2d(-130, 60)
    glEnd()

    glBegin(GL_TRIANGLES)
    glColor3f(.30, .30, .70)
    glVertex2d(-20, -80)
    glVertex2d(20, -80)
    glVertex2d(20, -20)
    glVertex2d(-20, -80)
    glVertex2d(20, -20)
    glVertex2d(-20, -20)
    glEnd()

    glBegin(GL_TRIANGLES)
    glColor3f(.30, .30, .70)
    glVertex2d(40, -12)
    glVertex2d(65, -12)
    glVertex2d(65, 13)
    glVertex2d(40, -12)
    glVertex2d(65, 13)
    glVertex2d(40, 13)
    glEnd()

    glBegin(GL_LINES)
    glColor3f(.0, .10, 0)
    glVertex2d(40.5, -12.5)
    glVertex2d(65.5, -12.5)
    glVertex2d(65.5, -12.5)
    glVertex2d(65.5, 12.5)
    glVertex2d(65.5, 12.5)
    glVertex2d(40.5, 12.5)
    glVertex2d(40.5, 12.5)
    glVertex2d(40.5, -12.5)
    glVertex2d(50, -12.5)
    glVertex2d(50, 12.5)
    glVertex2d(40.5, 0)
    glVertex2d(65.5, 0)
    glEnd()

    glBegin(GL_TRIANGLES)
    glColor3f(.30, .30, .70)
    glVertex2d(-65, -12)
    glVertex2d(-40, -12)
    glVertex2d(-40, 13)
    glVertex2d(-65, -12)
    glVertex2d(-40, 13)
    glVertex2d(-65, 13)
    glEnd()

    glBegin(GL_LINES)
    glColor3f(.15, .10, 0)
    glVertex2d(-65.5, -12.5)
    glVertex2d(-40.5, -12.5)
    glVertex2d(-40.5, -12.5)
    glVertex2d(-40.5, 12.5)
    glVertex2d(-40.5, 12.5)
    glVertex2d(-65.5, 12.5)
    glVertex2d(-65.5, 12.5)
    glVertex2d(-65.5, -12.5)    
    glVertex2d(-50, -12.5)
    glVertex2d(-50, 12.5)
    glVertex2d(-65.5, 0)
    glVertex2d(-40.5, 0)
    glEnd()

    glBegin(GL_TRIANGLES)
    glColor3f(.25, 0.5, 0.25)
    x=-250
    while(x<250):
        glVertex2d(x, -80)
        glVertex2d(x+20, -80)
        glVertex2d(x+5, -70)
        x+=5
    glEnd()
    glBegin(GL_TRIANGLES)
    glColor3f(.55, .35, .30)
    glVertex2d(-250,-250)
    glVertex2d(250,-250)
    glVertex2d(250,-80)
    glVertex2d(-250,-250)
    glVertex2d(250,-80)
    glVertex2d(-250,-80)
    glEnd()
    
def draw_rain():
    color=(0,0,1)
    glBegin(GL_LINES)
    for d in drops:
        a=d[0]
        c=d[1]
        glColor3f(*color)
        glVertex2d(a,c)
        glVertex2d(a+ rain_direction, c-12)
    glEnd()

def keyboard_listener(key, x, y):
    global t_r, t_g, t_b
    if key == b'l':  
        t_r, t_g, t_b= light
        print("DAY")
    elif key == b'd':  
        t_r, t_g, t_b= dark
        print("Night")
    glutPostRedisplay()

def special_key_listener(key, x, y):
    global rain_direction
    if key == GLUT_KEY_RIGHT:
        rain_direction += 1
        print("Rain direction right")
    elif key == GLUT_KEY_LEFT:
        rain_direction -= 1
        print("Rain direction left")
    glutPostRedisplay()

def setup_projection():
    glViewport(0, 0, WINDOW_WIDTH, WINDOW_HEIGHT)
    glMatrixMode(GL_PROJECTION)
    glLoadIdentity()
    glOrtho(-250, 250, -250, 250, 0, 1)
    glMatrixMode(GL_MODELVIEW)

def display():
    glClearColor(r, g, b, 1)
    glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
    glLoadIdentity()
    setup_projection()

    draw_housse()
    draw_rain()
    glutSwapBuffers()

def animate():
    global r, g, b
    for i in drops:
        i[1] -=speed
        if i[1]<-250:
            i[1]=250
            i[0]= random.randint(-250,250)
    if r>t_r:
        r=max(t_r, r-step)
    elif r<t_r:
        r=min(t_r, r+step)
    if g>t_g:
        g=max(t_g, g-step)
    elif g<t_g:
        g=min(t_g, g+step)
    if b>t_b:
        b=max(t_b, b-step)
    elif b<t_b:
        b=min(t_b, b+step)
    glutPostRedisplay()
    
def main():
    glutInit()
    glutInitDisplayMode(GLUT_RGBA)
    glutInitWindowSize(WINDOW_WIDTH, WINDOW_HEIGHT)
    glutInitWindowPosition(100, 100)
    glutCreateWindow(b"Rainfall and House")

    glutDisplayFunc(display)
    glutIdleFunc(animate)
    glutKeyboardFunc(keyboard_listener)
    glutSpecialFunc(special_key_listener)

    glutMainLoop()

# ===== Entry Point =====
if __name__ == "__main__":
    main()
