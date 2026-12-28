"""Pairwise continuity traces. Positive and negative labels do not imply permission to energise."""
from board import *
from copper import rt,audit,tracks,vias,as_board,preview,T,B
rt('J1.1',(16.95,18.8),(31.2,18.8),'X1.1',l=B,w=.60)
rt('J1.2',(21.95,11.2),(41.2,11.2),'X1.2',l=B,w=.60)
rt('J1.4',(26.4,20.4),(49.6,20.4),'X1.3',l=T,w=.40)
rt('J1.3',(26.4,9.6),(59.6,9.6),'X1.4',l=T,w=.40)
rt('J2.1',(17.3,36.8),(31.2,36.8),'X2.1',l=B,w=.60)
rt('J2.2',(12.3,29.2),(41.2,29.2),'X2.2',l=B,w=.60)
rt('J3.1',(23.375,36.525),(25.25,38.4),(49.6,38.4),'X2.3',l=T,w=.40)
rt('J3.2',(27.,35.325),(34.725,27.6),(59.6,27.6),'X2.4',l=T,w=.40)
if __name__=='__main__':
    assert not any(audit(planes=False))
    preview(scale=17,labels=True,filename='MT4.png')
