"""Single source of geometry for the arm, work cell, firmware export and the offline player."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REV = "P1"
SHOULDER_Z = 194.0
ARM, FORE = 210.0, 200.0
RADIUS = 350.0
# Tool offsets measured along the local +Y axis from joint 5.
WRIST_BACK = 44.0
FACE = WRIST_BACK + 44.0
HUB = FACE + 11.0
# ATI QC-11. The complete ordered master plus the SIP and adapter must span
# 39.90 from A61 to its mating plane. The cell datums remain unchanged.
MASTER = HUB + 24.4
SEAM = MASTER + 15.5
COUPLER = SEAM + 20.6
CARRIER = COUPLER + 14.8
GRIP = CARRIER + 8.0
FINGERTIP = GRIP + 67.3
TCP = {"none": SEAM, "T1": FINGERTIP + 14.4, "T2": 239.0}
DOCK_Z = 304.0  # joint 5, with the coupling fully seated
DOCKS = {"T1": (-267.0, -60.0, DOCK_Z), "T2": (267.0, -60.0, DOCK_Z)}
STAND_Z = DOCK_Z - GRIP
LOCK_GAP = 0.50
# x,y,z of the feature picked up.  Boxes use the underside of the mushroom head.
PICK = {"T1": (-56., 217., 40.), "T2": (55., 239., 26.)}
DROP = {"T1": (-214., 155., 40.), "T2": (214., 155., 26.)}
PARK = (187.0, -90.0, 348.0)
DECK = (-400., -150., 400., 450.)  # xmin,ymin,xmax,ymax
CAMERA = (0., 230., 755.)
# Deliberately narrow working range. The CAD defines the geometric zero,
# independent of encoder zero, which is measured separately for each unit.
LIMITS = ((-121.,121.),(-10.,145.),(-140.,-23.),(-75.,75.),(-135.,35.),(-135.,135.))
SPEED = (40.,30.,35.,42.,45.,59.)         # deg/s, prototype trajectory caps
ACCEL = (85.,70.,80.,100.,105.,120.)      # deg/s²
MODELS = ("RS00","RS03","RS06","RS00","RS00","RS05")
MOTOR_KG = (0.310,0.928,0.621,0.310,0.310,0.243)
REFERENCE_NM = (5.,20.,11.,5.,5.,1.6)
PAYLOAD_KG = {"T1": .300, "T2": .060}
# Polygon for the tray and the four calibration targets, in table coordinates.
ROI = (-110.,165.,110.,295.)
MARKS = {1:(-130.,140.), 2:(130.,140.), 3:(130.,320.), 4:(-130.,320.)}
MARK_MM = 24.
BASE_HOLES = [(x,y) for x in (-74.,74.) for y in (-74.,74.)]
POSTS = [(x,y) for x in (-52.,52.) for y in (-52.,52.)]

# Ten physical ArUco patterns. Empty-pocket patterns sit 0.05 below the
# supporting surface. Their presence, not absence of a part code, proves a view.
FLOOR={"T1":13.,"T2":24.4}
WITNESS={n+i:(u,v,FLOOR[k]-.05) for n,slots in [(30,PICK),(20,DROP)]
         for i,(k,(u,v,z)) in enumerate(slots.items(),1)}
PIECES={11:("T1",12.,-24.,0.,18.),12:("T2",12.,0.,15.,26.)}
CODE_IDS=tuple(sorted([*MARKS,*WITNESS,*PIECES]))
