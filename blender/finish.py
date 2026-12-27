"""CMF specification. Keep all locating faces, grounding faces and bores free of coatings."""
COLORS={
 'PVC-R':('aa1922',0,.40,.19),'PVC-B':('145b98',0,.48,.12),'PVC-Br':('65341d',0,.42,.07),'PVC-Y':('e5bc45',0,.48,.13),
 'Ruby':('aa091b',.72,.255,.45),'Crimson':('700b1b',.67,.34,.33),
 'Champagne':('d7ab5b',.82,.285,.19),'PaleGold':('efcd82',.84,.25,.14),
 'Basalt':('1e222a',.5,.34,.13),'Ash':('393e47',.52,.32,.18),
 'Steel':('abb1b9',.78,.30,.15),'Nickel':('828c96',.86,.255,.18),
 'Oxide':('16191f',.6,.35,.10),'Ink':('101319',.08,.48,.0),'Rubber':('1c2027',.0,.60,.0),
 'White':('edece7',.0,.34,.05),'Ivory':('e4e2d7',.0,.35,.06),'Silicon':('161a20',.05,.48,.04),
 'Tray':('38404b',.18,.52,.04),'Marine':('195954',.17,.32,.2),'BlackPCB':('131a24',.08,.33,.10),
 'Table':('646d7a',.61,.48,.02),'Flag':('eeeeee',.0,.71,0),'Optic':('162735',.64,.085,.73),
 'Lens':('c5d9e1',.0,.105,.33),'Copper':('be783e',.82,.22,.18),'Tin':('c5c9ca',.86,.31,.22),
 'Gold':('d5a13c',.93,.28,.12),'Amber':('ef9222',.2,.32,.18),'GlassGreen':('72b873',.06,.30,.30),
 'Polar':('49607b',.16,.29,.35),'Ceramic':('b99467',.10,.40,.04),'Silk':('f2ecd7',.0,.55,.0)}
SCHEME={'Ruby':'E11 E12 A11 A21 A31 A41 A52 M01 D01 V04 K01 K02',
 'Crimson':'A32 M02 V01 B03 A53','Champagne':'A12 A22 A51 A61 B06 D02 T11 T21 E22',
 'PaleGold':'HS45 HS10 ZP-N E-BADGE','Basalt':'B01 A42 T22 T23 V02 V03 E01 D03 R01 CAM MH16',
 'Ivory':'PT15 PTE','Ash':'PTC B02 T12 B04 MH16-J','Nickel':'R02 R03 R04 N04 RU85-I RU85-O D04 D04N QC-M QC-T QDP W03 N03 D05',
 'Ink':'OPT B05','Table':'W01','Rubber':'E-FOOT ZP16','Tray':'W11 W12','Lens':'E21','Flag':'W02',
 'Marine':'P03 S2-PCB','White':'P02','BlackPCB':'P01','CrimsonBoard':'FIO-PCB'}
def finish(p):
    code=p.code
    for k,v in SCHEME.items():
        if code in v.split():return k if k!='CrimsonBoard'else 'Crimson'
    if code.startswith(('E3','E4')):return 'Rubber'
    if code.startswith('RS'):return 'Ash'if code.endswith('-R')else'Basalt'
    if code.startswith('SH')or code=='QS14':return 'Oxide'
    return 'Steel'
