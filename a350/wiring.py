"""Installation schedule. Terminal blocks run from -X to +X in the console top view.

The coordinates refer to the underside of E01. All lengths in mm.
"""
RAIL_Y=136.
# label, strip centre, side (-1 front), cable order, identifiers from left to right
GROUPS=(
    ('X11',-91.5,-1,('P01','P02')),
    ('X12',-40.,-1,('S01',)),
    ('X21',53.5,-1,('Y01','Y02','Y03','Y04')),
    ('X22',100.5,-1,('P03',)),
    ('X31',-39.,1,('S02',)),
    ('X41',64.,1,tuple(f'I{i:02d}'for i in range(1,9)))
)
DUTY={
 'H01':'状态回读','H02':'先导 1、2','H03':'先导 3、4',
 'P01':'控制器电源','P02':'先导电源','P03':'现场电源','P04':'3.3 V 串口',
 'C01':'CAN1 肩肘链','C02':'CAN2 腕链','S01':'T1 / T2 入座','S02':'气源与外部许可',
 'Y01':'快换解锁','Y02':'张爪','Y03':'真空','Y04':'照明使能',
 'I01':'锁紧气压','I02':'解锁位置与气压串联','I03':'T1 编码','I04':'T2 编码',
 'I05':'闭爪','I06':'真空达标','I07':'开爪','I08':'独立锁定确认'}
ENDS={
 'H01':('GND','VEX','PL_N','CLOCK','SER','Q7'),
 'H02':('VL12','DO1','DO2'),'H03':('VL34','DO3','DO4'),
 'P01':('FU1+24','0VC'),'P02':('FU2+24','0VC'),'P03':('FU3+24','0VF'),
 'P04':('USB-UART.GND','USB-UART.RX','USB-UART.TX'),
 'C01':('CAN1.H','CAN1.L','REF1'),'C02':('CAN2.H','CAN2.L','REF2'),
 'S01':('D04-T1.OUT','D04-T2.OUT','0VDI'),'S02':('PS0.NO','KOK.NO','DI_COM.TEST'),
 'Y01':('V1.+','V1.-'),'Y02':('V2.+','V2.-'),'Y03':('V3.+','V3.-'),'Y04':('K4.+','K4.-'),
 'I01':('PS1.C','PS1.NO','PARK-I01-'),'I02':('LS7.+','PS2.NO','LS7.0'),
 'I03':('MT.1','MT.2','PARK-I03'),'I04':('MT.3','MT.4','PARK-I04'),
 'I05':('MT.5','MT.6','MT.8'),'I06':('PS6.C','PS6.NO','PARK-I06-'),
 'I07':('PARK-I07+','MT.7','PARK-I07-'),'I08':('LS8.+','LS8.OUT','LS8.0')}
def terminals():
    result={}
    for bank,cent,side,names in GROUPS:
        N=sum(len(ENDS[k])for k in names)
        i=0
        for k in names:
            for j,tag in enumerate(ENDS[k]):
                x=cent+(i+.5-N/2)*3.5
                result[k,j+1]=dict(bank=bank,position=i+1,ref=f'{bank}.{i+1:02}',name=tag,x=x,y=side*RAIL_Y)
                i+=1
    return result
