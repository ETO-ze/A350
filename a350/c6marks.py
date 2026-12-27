"""Lid witness artwork. Independent of ArUco carrier and station IDs.

Viewed from +Z. A,B lie on the +Y half. First row is the +Y side of
each 22 x 12 mm sticker, and the ink is centred inside a white margin.
"""
CENTRES=((-20.5,30.),(20.5,30.),(-20.5,-30.),(20.5,-30.))
INK=(
('1001001110','1101100010','0100111011','1101101000','1001000110'),
('1011100101','0001101100','0110010111','1000101010','1011001110'),
('1101100010','0100011010','1011000110','1110001001','0010111100'),
('0111010010','1100110010','1010001011','0011011101','1001001001'))
def tiles(i):
    for j,row in enumerate(INK[i]):
        for k,v in enumerate(row):
            if int(v):yield 2*k-9.,4.-2*j,2.,2.
