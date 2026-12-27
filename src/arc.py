"""Tangent Arc and three explicitly synthetic controls. All coordinates in mm."""
from shape import Plan
from study import FLAT
ARC=Plan('Arc',depth=440,lip=615,lean=.48,knee=675,stop=935,
         extension=40,reach=13,crown=19,skew=2.4)
MATCH=Plan('Box-E',depth=440,lip=615,extension=40,reach=13)
BOX=Plan('Box',depth=440,lip=555,extension=40)
def plans():
    return {p.name:p for p in [ARC,MATCH,BOX,FLAT]}
