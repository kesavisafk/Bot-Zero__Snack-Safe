import cadquery as cq, math, os, itertools

# ============ SCREW HOLE SIZES (mm) ============
M3_PILOT = 3.0      # hole in posts/bosses/standoffs that an M3 screw cuts its own thread into (was 2.5-2.6)
M3_CLEAR = 3.6      # clearance hole an M3 screw passes through (was 3.4); countersink grows to 7.0

# ============ MAIN SIZE ============
W, H = 160.0, 130.0          # face size (mm)
WALL = 4.0
LID_D = 30.0
BASE_D = 65.0
HY = H/2                      # 65
PLATE_T = 3.0
Z0, Z1 = LID_D+PLATE_T, LID_D+PLATE_T+BASE_D
OUT = "out"   # STEP/STL files are written here
os.makedirs(OUT, exist_ok=True)

# ============ LOCK MECHANISM (designed along the top wall, then turned onto the RIGHT wall) ============
MECH_TOP = 71.0               # local frame: wall inner face at y=71
BY, BZ   = 66.0, 23.5         # bolt axis (y,z); bolt slides along local X
PIN_D, HOLE_D = 5.0, 5.4
TIP_LOCK = -11.0
R_P      = 6.5
STROKE   = math.pi*R_P        # 20.4 mm
XP, ZP   = 40.0, 14.0
RACK_A, RACK_B = 16.6, 45.0
RACK_Z0, RACK_Z1 = 19.5, 27.5
MX, MY = (W/2-WALL) - MECH_TOP, 20.0     # shift after the 90 deg turn
def T(s):                                 # local mechanism frame -> world (bolt now runs along Y on the right wall)
    return s.rotate((0,0,0),(0,0,1),-90).translate((MX,MY,0))

def box(x0,x1,y0,y1,z0,z1):
    return cq.Workplane("XY").box(x1-x0,y1-y0,z1-z0,centered=False).translate((x0,y0,z0))
def xcyl(x0,x1,y,z,r):
    return cq.Workplane("YZ").workplane(offset=x0).center(y,z).circle(r).extrude(x1-x0)
def ycyl(x,z,y_start,y_end,r):
    return cq.Workplane("XZ", origin=(0,y_start,0)).center(x,z).circle(r).extrude(y_start-y_end)

# ================= CONSOLE =================
console = cq.Workplane("XY").box(W,H,LID_D,centered=(True,True,False)).edges("|Z").fillet(8)
inner = cq.Workplane("XY").workplane(offset=WALL).rect(W-2*WALL,H-2*WALL).extrude(LID_D).edges("|Z").fillet(5)
console = console.cut(inner)

# --- 16x2 LCD (PCB 80x36, holes 75x31, window 66x16) ---
LCD_CY = 34.0
LCD_W, LCD_H = 66.0, 16.0
LCD_HX, LCD_HY = 75.0, 31.0
LCD_STANDOFF = 11.0          # PCB top -> bezel front. MEASURE YOUR MODULE.
console = console.cut(box(-LCD_W/2,LCD_W/2,LCD_CY-LCD_H/2,LCD_CY+LCD_H/2,-1,WALL+1))
LED_X = 43.0
for x in (-LED_X,LED_X):
    console = console.cut(cq.Workplane("XY").center(x,LCD_CY).circle(2.6).extrude(WALL+2).translate((0,0,-1)))
named = {}                    # solids used for the overlap check
lcd_standoffs=[]
for sx in (-1,1):
    for sy in (-1,1):
        px, py = sx*LCD_HX/2, LCD_CY+sy*LCD_HY/2
        s_ = cq.Workplane("XY").center(px,py).circle(3.4).extrude(LCD_STANDOFF).translate((0,0,WALL-0.01))
        lcd_standoffs.append(s_)
        console = console.union(s_.cut(cq.Workplane("XY").center(px,py).circle(M3_PILOT/2).extrude(LCD_STANDOFF-1).translate((0,0,WALL+1))))

# --- dial: encoder hole + tick marks ---
ENC_Y = -24.0
console = console.cut(cq.Workplane("XY").center(0,ENC_Y).circle(3.9).extrude(WALL+2).translate((0,0,-1)))
for i in range(60):
    L = 5.0 if i%5==0 else 3.0
    t = (cq.Workplane("XY").box(0.8,L,0.7,centered=False).translate((-0.4,30,-0.1))
         .rotate((0,0,0),(0,0,1),i*6).translate((0,ENC_Y,0)))
    console = console.cut(t)

# --- speaker grille (28 mm speaker), left of the dial ---
SPK_X, SPK_Y = -55.0, -24.0
SPK_HOLE_D, PITCH, GRILLE_R = 2.2, 4.2, 10.5
for row in range(-6,7):
    for col in range(-6,7):
        gx = col*PITCH + (PITCH/2 if row%2 else 0)
        gy = row*PITCH*math.sqrt(3)/2
        if math.hypot(gx,gy) <= GRILLE_R:
            console = console.cut(cq.Workplane("XY").center(SPK_X+gx,SPK_Y+gy).circle(SPK_HOLE_D/2).extrude(WALL+2).translate((0,0,-1)))
spk_ring = cq.Workplane("XY").center(SPK_X,SPK_Y).circle(16.5).circle(14.5).extrude(6).translate((0,0,WALL-0.01))
console = console.union(spk_ring)

# --- screw posts for the back plate (M3 self-tap). Right side avoids the lock mechanism. ---
POSTS = [(-68,53),(-68,0),(-68,-53),(56,53),(56,14),(68,-53)]
post_solids=[]
for (cx,cy) in POSTS:
    p_ = cq.Workplane("XY").center(cx,cy).circle(4.5).extrude(LID_D-WALL).translate((0,0,WALL))
    post_solids.append(p_)
    console = console.union(p_.cut(cq.Workplane("XY").center(cx,cy).circle(M3_PILOT/2).extrude(LID_D).translate((0,0,WALL))))

# --- lock mechanism, console side (built in local frame, then turned onto the right wall) ---
SERVO_X0, SERVO_X1 = 23.0, 45.7      # SG90 / MG90S body length 22.7
SERVO_CLEAR = 0.4                    # extra room each side so it slides in
SERVO_Z0, SERVO_Z1 = 7.9, 20.1       # body 12.2 wide, centred on the pinion height z=14
blockL = box(-34,-8,62,MECH_TOP,17,LID_D)
blockR = box(8,14,62,MECH_TOP,17,LID_D)
bar    = box(14,66,62,MECH_TOP,27.8,LID_D)
cradle = box(16,53,40,55,WALL,24)
cradle = cradle.cut(box(SERVO_X0-SERVO_CLEAR,SERVO_X1+SERVO_CLEAR,39,56,SERVO_Z0,LID_D+1))   # open to the back: drop the servo in
for fx in (SERVO_X0-2.3, SERVO_X1+2.3):
    cradle = cradle.cut(ycyl(fx,(SERVO_Z0+SERVO_Z1)/2,56,50,0.9))
mech_c = blockL.union(blockR).union(cradle).cut(xcyl(-36,15,BY,BZ,HOLE_D/2))
console = console.union(T(mech_c))
for nm,s_ in (("blockL",blockL),("blockR",blockR),("cradle",cradle)): named[nm]=T(s_)

# --- USB-C charge port on the LEFT wall ---
USB_Y, USB_Z = 27.0, 9.2
console = console.cut(box(-W/2-1,-W/2+WALL+1,USB_Y-7,USB_Y+7,USB_Z-3.75,USB_Z+3.75))   # 14 x 7.5 mm: fits a USB-C plug body
tray_pad = box(-W/2+WALL-0.01,-48,USB_Y-9.2,USB_Y+9.2,WALL-0.01,6)                    # board sits on this
tray_r1  = box(-W/2+WALL-0.01,-48,USB_Y-10.4,USB_Y-9.0,WALL-0.01,9.5)                 # side rails, 18 mm gap for a 17 mm TP4056 board
tray_r2  = box(-W/2+WALL-0.01,-48,USB_Y+9.0,USB_Y+10.4,WALL-0.01,9.5)
console = console.union(tray_pad).union(tray_r1).union(tray_r2)
named["tray_pad"],named["tray_r1"],named["tray_r2"] = tray_pad,tray_r1,tray_r2

# ================= SNACK BASE =================
base = cq.Workplane("XY").box(W,H,BASE_D,centered=(True,True,False)).translate((0,0,Z0)).edges("|Z").fillet(8)
cav = cq.Workplane("XY").workplane(offset=Z0-1).rect(W-2*WALL,H-2*WALL).extrude(BASE_D-5+1).edges("|Z").fillet(5)
base = base.cut(cav)
base = base.cut(box(-60,60,-40,40,Z1-6,Z1+1)).cut(box(-68,68,-48,48,Z1-3,Z1+1))   # window + acrylic recess
# locking tab (enters the console through the back-plate slot) - local frame, turned onto the right wall
mech_b = box(-7.5,7.5,62.5,70,18,Z0+0.5).union(box(-7.5,7.5,62.5,72,Z0,Z0+4)).cut(xcyl(-9,9,BY,BZ,HOLE_D/2))
base = base.union(T(mech_b)) if False else base
# (union first, hole cut after, so the hole is not refilled)
tab_solid = T(box(-7.5,7.5,62.5,70,18,Z0+0.5).union(box(-7.5,7.5,62.5,72,Z0,Z0+4)))
base = base.union(tab_solid).cut(T(xcyl(-9,9,BY,BZ,HOLE_D/2)))
# handle seats
HZ = (Z0+Z1)/2
for sx in (-1,1):
    x = sx*44
    base = base.cut(box(x-6.3,x+6.3,HY-2,HY+0.1,HZ-10.3,HZ+10.3))
    base = base.union(ycyl(x,HZ,HY-3,HY-17,5.5))
    base = base.cut(ycyl(x,HZ,HY-1.5,HY-17.5,2.2))
for x in (-60,60):                                           # rubber feet pockets
    base = base.cut(cq.Workplane("XZ").center(x,Z0+BASE_D/2).circle(6).extrude(-2).translate((0,-HY,0)))

# ================= BACK COVER PLATE =================
PLATE_SCREWS = POSTS
plate = (cq.Workplane("XY").box(W,H,PLATE_T,centered=(True,True,False)).translate((0,0,LID_D)).edges("|Z").fillet(8))
plate = plate.cut(T(box(-8.3,8.3,62,70.8,LID_D-1,Z0+1)))
for (px,py) in PLATE_SCREWS:
    plate = plate.cut(cq.Workplane("XY").center(px,py).circle(M3_CLEAR/2).extrude(PLATE_T+2).translate((0,0,LID_D-1)))
    plate = plate.cut(cq.Workplane("XY").add(cq.Solid.makeCone(M3_CLEAR/2,M3_CLEAR/2+1.7,1.7,cq.Vector(px,py,Z0-1.7),cq.Vector(0,0,1))))

# the rack-retaining bar is now a rib on the underside of the back plate (so the servo can be dropped in from the back first)
plate = plate.union(T(box(14,66,63,MECH_TOP,27.8,LID_D)))

# ================= EXTERNAL HINGES =================
HG_LEN, HG_LEAF, HG_T, HG_KNUCKLE, HG_PIN, HG_GAP = 55.0, 20.0, 3.0, 8.0, 3.0, 1.0
HG_CX   = (-40.0, 40.0)
HG_HOLE_DX = 17.5
CZ_HOLE = Z0 - HG_GAP/2 - HG_LEAF/2
BZ_HOLE = Z0 + HG_GAP/2 + HG_LEAF/2
boss_solids=[]
for cx in HG_CX:
    for dx in (-HG_HOLE_DX, HG_HOLE_DX):
        x = cx+dx
        b1 = ycyl(x,CZ_HOLE,-HY+12,-HY+3,4); boss_solids.append(b1)
        console = console.union(b1).cut(ycyl(x,CZ_HOLE,-HY+12.5,-HY-1.1,M3_PILOT/2))
        base    = base.union(ycyl(x,BZ_HOLE,-HY+12,-HY+3,4)).cut(ycyl(x,BZ_HOLE,-HY+12.5,-HY-1.1,M3_PILOT/2))
for i,b_ in enumerate(boss_solids): named[f"boss{i}"]=b_
hinge_ref = None
for cx in HG_CX:
    x0,x1 = cx-HG_LEN/2, cx+HG_LEN/2
    h = box(x0,x1,-HY-HG_T,-HY,Z0-HG_GAP/2-HG_LEAF,Z0-HG_GAP/2)
    h = h.union(box(x0,x1,-HY-HG_T,-HY,Z0+HG_GAP/2,Z0+HG_GAP/2+HG_LEAF))
    h = h.union(xcyl(x0,x1,-HY-HG_KNUCKLE/2,Z0,HG_KNUCKLE/2)).cut(xcyl(x0-1,x1+1,-HY-HG_KNUCKLE/2,Z0,HG_PIN/2))
    for dx in (-HG_HOLE_DX,HG_HOLE_DX):
        for zz in (CZ_HOLE,BZ_HOLE):
            h = h.cut(ycyl(cx+dx,zz,-HY+0.1,-HY-HG_T-0.1,1.7))
    hinge_ref = h if hinge_ref is None else hinge_ref.union(h)

lcd = box(-40,40,LCD_CY-18,LCD_CY+18,WALL+LCD_STANDOFF,WALL+LCD_STANDOFF+1.6)
lcd = lcd.union(box(-35.5,35.5,LCD_CY-12,LCD_CY+12,WALL,WALL+LCD_STANDOFF))

# ================= HANDLE =================
handle = cq.Workplane("XY").workplane(offset=HZ-10).center(0,HY+18).rect(100,40).extrude(20)
handle = handle.cut(box(-38,38,HY-3,HY+28,HZ-11,HZ+11)).edges("|Z").fillet(3)
for sx in (-1,1):
    handle = handle.cut(ycyl(sx*44,HZ,HY-2,HY+16,1.65))

# ================= KNOB / ACRYLIC =================
skirt = cq.Workplane("XY").circle(24).extrude(3).faces("<Z").edges().chamfer(0.6)
body  = cq.Workplane("XY").workplane(offset=3).circle(22.5).extrude(12).faces(">Z").edges().fillet(2.0)
for i in range(30):
    ang = math.radians(i*12)
    body = body.cut(cq.Workplane("XY").workplane(offset=3).center(22.9*math.cos(ang),22.9*math.sin(ang)).circle(1.5).extrude(13))
knob = skirt.union(body)
knob = knob.cut(cq.Workplane("XY").workplane(offset=14.2).circle(15.4).circle(14.2).extrude(1))
knob = knob.cut(cq.Workplane("XY").circle(3.1).extrude(12).intersect(box(-4,1.6,-4,4,0,12)))
KNOB_Z = -15.8
acrylic = box(-67.5,67.5,-47.5,47.5,Z1-3,Z1)

# ================= BOLT + PINION (local frame = bolt0/pinion0, world = turned) =================
pin = xcyl(TIP_LOCK,RACK_A+0.5,BY,BZ,PIN_D/2).faces("<X").chamfer(0.6)
rack = box(RACK_A,RACK_B,BY-3,BY+3,RACK_Z0,RACK_Z1)
for k in range(-7,2):
    xs = XP + k*math.pi
    rack = rack.cut(cq.Workplane("XZ", origin=(0,BY+3.5,0))
        .polyline([(xs-1.1,RACK_Z0-0.1),(xs+1.1,RACK_Z0-0.1),(xs+0.6,RACK_Z0+2.25),(xs-0.6,RACK_Z0+2.25)]).close().extrude(7))
bolt0 = pin.union(rack)
N, R_ROOT, R_TIP = 13, 5.25, 7.5
d1, d2 = 1.2/R_ROOT, 0.45/R_TIP
pts=[]
for k in range(N):
    t = math.pi/2 + k*2*math.pi/N
    for r,dt in ((R_ROOT,-d1),(R_TIP,-d2),(R_TIP,d2),(R_ROOT,d1)):
        pts.append((XP+r*math.cos(t+dt), ZP+r*math.sin(t+dt)))
pinion0 = cq.Workplane("XZ", origin=(0,BY+2.5,0)).polyline(pts).close().extrude(5)
pinion0 = pinion0.cut(ycyl(XP,ZP,BY-2.4,BY-2.4+4,2.4)).cut(ycyl(XP,ZP,BY+2.6,BY-2.6,1.1))
bolt, pinion = T(bolt0), T(pinion0)

parts = dict(console=console, snack_base=base, handle=handle, knob=knob, acrylic_window=acrylic,
             bolt=bolt, pinion=pinion, hinge_reference=hinge_ref, back_plate=plate)
for n,p in parts.items():
    cq.exporters.export(p,f"{OUT}/snacksafe_{n}.step"); cq.exporters.export(p,f"{OUT}/snacksafe_{n}.stl")

def variants(unlocked):
    b = T(bolt0.translate((STROKE,0,0))) if unlocked else bolt
    pn = T(pinion0.rotate((XP,0,ZP),(XP,1,ZP),180)) if unlocked else pinion
    return b, pn
def build(unlocked):
    b,pn = variants(unlocked)
    return (cq.Assembly()
      .add(console,name="console",color=cq.Color(.85,.85,.85)).add(base,name="snack_base",color=cq.Color(.1,.1,.1))
      .add(handle,name="handle",color=cq.Color(.1,.5,1)).add(knob.translate((0,ENC_Y,KNOB_Z)),name="knob",color=cq.Color(.9,.1,.1))
      .add(plate,name="back_plate",color=cq.Color(.3,.3,.3)).add(acrylic,name="acrylic",color=cq.Color(.6,.8,1))
      .add(b,name="bolt",color=cq.Color(.7,.7,.75)).add(pn,name="pinion",color=cq.Color(.9,.8,.1))
      .add(hinge_ref,name="hinges",color=cq.Color(.1,.5,1)).add(lcd,name="lcd_ref",color=cq.Color(.2,.6,.2)))
for st in (False,True):
    build(st).export(f"{OUT}/snacksafe_assembly_{'unlocked' if st else 'locked'}.step")

# ================= CHECKS =================
def vol(a,b):
    try: return a.intersect(b).val().Volume()
    except Exception: return 0.0
print("valid:",{n:p.val().isValid() for n,p in parts.items()})
for st in (False,True):
    b,pn = variants(st)
    print("UNLOCKED" if st else "LOCKED", " bolt∩console/base/handle/plate:",
          [round(vol(b,o),2) for o in (console,base,handle,plate)], " pinion∩console/base:", [round(vol(pn,o),2) for o in (console,base)])
print("hinge∩console/base/handle/plate:",[round(vol(hinge_ref,o),2) for o in (console,base,handle,plate)])
print("lcd∩console/bolt:",round(vol(lcd,console),2),round(vol(lcd,bolt),2))
print("plate∩console/base/bolt:",[round(vol(plate,o),2) for o in (console,base,bolt)])
print("handle∩base/console:",round(vol(handle,base),2),round(vol(handle,console),2),
      " console∩base:",round(vol(console,base),2)," knob∩console:",round(vol(knob.translate((0,ENC_Y,KNOB_Z)),console),2))
# overlaps between separately-placed features inside the console
feat = dict(named)
for i,p_ in enumerate(post_solids): feat[f"post{i}"]=p_
for i,p_ in enumerate(lcd_standoffs): feat[f"lcdsd{i}"]=p_
feat["spkring"]=spk_ring
bad=[]
for (a_,sa),(b_,sb) in itertools.combinations(feat.items(),2):
    v=vol(sa,sb)
    if v>0.5: bad.append((a_,b_,round(v,1)))
print("feature overlaps (should be empty):",bad)
# mechanism parts vs plate holes / posts are covered above; speaker ring vs lcd ref:
print("spkring∩lcd ref:",round(vol(spk_ring,lcd),2))
print("--- volumes (cm3) / bbox ---")
for n,p in parts.items():
    bb=p.val().BoundingBox(); print(n, round(p.val().Volume()/1000,1),"cm3", round(bb.xlen),"x",round(bb.ylen),"x",round(bb.zlen))
