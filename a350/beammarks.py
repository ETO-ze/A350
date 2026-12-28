"""Bench-only optical markers. Centres in the GB1 or GB2/3 part frame."""
from functools import lru_cache
import numpy as np
CORNERS=((-62.5,62.5),(62.5,62.5),(62.5,-62.5),(-62.5,-62.5))
FIXED=((123.,43.),(123.,-43.))
ANCHORS={'GB1':dict(zip((68,69),FIXED)),
         'GB2':dict(zip(range(60,64),CORNERS)),
         'GB3':dict(zip(range(64,68),CORNERS))}
INK=11.2
EDGE=15.
Z={'GB1':8.15,'GB2':16.25,'GB3':16.25}
def corners(center,size=INK):
    return np.array(center)+np.array([[-1.,1.],[1.,1.],[1.,-1.],[-1.,-1.]])*size*.5
@lru_cache(None)
def dictionary():
    import cv2 as cv
    return cv.aruco.getPredefinedDictionary(cv.aruco.DICT_5X5_100)
def pattern(n):
    import cv2 as cv
    return cv.aruco.generateImageMarker(dictionary(),int(n),7)==0
def artwork(n,center):
    for j,i in np.argwhere(pattern(n)):
        yield center[0]+(i-3)*INK/7,center[1]+(3-j)*INK/7,INK/7,INK/7
