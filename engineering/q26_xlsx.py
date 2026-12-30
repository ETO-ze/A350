"""Q26 quantity, receiving, estimates and replenishment workbook.

Initial caches are written too. No macros and no external data connection.
"""
import xlsxwriter
from .q26_supply import OUT,read,SELECTIONS
from a350.supply26 import db,choose,qty,parse

PATH=OUT/'A350-Q26.xlsx'
DARK='#142735'
RED='#99283D'
NAVY='#285B80'
GOLD='#A16D25'
TEAL='#12665E'
PAPER='#F0F4F7'
GREY='#526273'
BROWN='#834D17'
BLUE='#E7F3FF'
SUN='#FFF0D7'
PALE='#E7F6EE'
FMT='#,##0.###;[Red](#,##0.###);–'
MONEY='#,##0.00;[Red](#,##0.00);0.00'
UNITS='#,##0.0##;[Red](#,##0.0##);0'
DEF=parse([1,0,1,1])
OPTION='配置'
TABS=['配置','备料','分袋','加工','原材','下料','线号','差异','预算','依据']
CNY='¥'


def settings(c):
    return dict(font_name='Microsoft YaHei',font_size=10,font_color=DARK,valign='vcenter',**c)


def build(dest=PATH,selection=DEF,exercise=False):
    meta,tables=db()
    base,delivery=choose(selection,(meta,tables))
    book=xlsxwriter.Workbook(str(dest),{'strings_to_formulas':False,'strings_to_urls':False})
    book.set_properties(dict(title='A350 Q26.1   /   备料、分袋与首台预算',author='A350'))
    pages={n:book.add_worksheet(n)for n in TABS}
    styles={}
    def style(**d):
        key=tuple(sorted(d.items()))
        if key not in styles:
            props=settings({})
            props.update(d)
            styles[key]=book.add_format(props)
        return styles[key]
    def cell(odd=False,kind='normal',num='',wrap=False):
        bg={'normal':'#FAFCFD'if not odd else PAPER,'id':'#EDF1F5'if not odd else'#E2EAF0',
            'input':BLUE,'auto':PALE,'warn':SUN}[kind]
        return style(bg_color=bg,bold=kind in ('id','auto'),text_wrap=wrap,font_size=9.5,
            num_format=num or 'General',font_color={'input':NAVY,'auto':TEAL,'warn':BROWN}.get(kind,DARK),
            border=1,border_color='#FFFFFF',align='right'if num else'left',indent=1)
    def panel(sh,cols,title,text,color,fit=True):
        sh.hide_gridlines(2);sh.set_zoom(85);sh.set_tab_color(color)
        sh.set_landscape();sh.set_paper(8);sh.set_margins(.25,.25,.4,.46)
        if fit:sh.fit_to_pages(1,0)
        sh.set_footer('&L&A    /    Q26.1    /    INTERNAL&C&P    /    &N&R单位按表头')
        for j,v in enumerate(cols):sh.set_column(j,j,v)
        z=min(len(cols)-1,7)
        sh.merge_range(0,0,0,z,'A350    /    '+title,style(bg_color=DARK,font_color='white',bold=True,font_size=16,indent=1))
        sh.merge_range(1,0,1,z,text,style(bg_color=color,font_color='white',font_size=10,indent=1,text_wrap=True))
        sh.set_row(0,35);sh.set_row(1,34)
        if sh.name!=OPTION:
            sh.write_url('A3',"internal:'配置'!A1",style(font_color=NAVY,bold=True,underline=True),'返回配置')
            sh.set_row(2,20)
    def table(sh,heads,rows,frozen=1,head=4):
        fmt=style(bg_color=DARK,font_color='white',bold=True,font_size=9.4,align='center',text_wrap=True)
        sh.set_row(head,31)
        sh.write_row(head,0,heads,fmt)
        sh.autofilter(head,0,head+rows,len(heads)-1)
        sh.freeze_panes(head+1,frozen)
        sh.repeat_rows(head);sh.repeat_columns(0,frozen-1)
        sh.print_area(0,0,head+rows,len(heads)-1)
    def validation(sh,ref,kind='integer',lo=0,hi=1000000):
        rule={'validate':'list','source':kind}if isinstance(kind,list)else {'validate':kind,'criteria':'between','minimum':lo,'maximum':hi}
        sh.data_validation(ref,{**rule,'error_type':'stop','error_title':'请核实输入','error_message':'请选择允许的项目，或填入范围内的数字。'})
    def bar(sh,i,name):
        sh.merge_range(i,0,i,7,name,style(bg_color=DARK,bold=True,font_color='#FFFFFF',indent=1))
        sh.set_row(i,25)
    def pick(r,first='E'):
        i=ord(first)
        return (f"=IF('配置'!$C$4=\"Drive\",{first}{r},{chr(i+1)}{r})*'配置'!$C$5+"+
             f"{chr(i+2)}{r}*'配置'!$C$6+{chr(i+3)}{r}*'配置'!$C$7")
    data=tables['Variants'];last=5+len(data)
    sh=pages['配置']
    panel(sh,[15,20,18,14,15,19,18,21],'Q26.1    单台配置与采购','蓝底单元格可填。先选整机型号和台数，再按实际需要加共享工装。右侧状态汇总来自备料页。',RED)
    mode='S48'if selection['S48']else'Drive'
    sh.set_zoom(95);sh.freeze_panes(2,0)
    for i,(name,value,hint,v)in enumerate([
      ('01    单一整机版本',mode,'参与备料的采购号',('COUNTIF','I',base['sku'])),
      ('02    整机台数',sum(list(selection.values())[:2]),'尚缺价格或依据',('COUNTIF','T',base['sku'])),
      ('03    共享检修托架',selection['托架'],'已确认采购小计    元',('SUM','S',0)),
      ('04    共享量具套数',selection['量具'],'完整采购金额    元',('',None,'待补价'))],3):
        sh.set_row(i,31)
        sh.merge_range(i,0,i,1,name,cell(i%2,'id'));sh.write(i,2,value,cell(False,'input'))
        sh.merge_range(i,4,i,5,hint,cell(i%2,'id'))
        s=cell(False,'auto'if i!=6 else'warn',MONEY if i>4 else'0')
        sh.merge_range(i,6,i,7,'',s)
        name1,col1,cache=v
        formula=['=COUNTIF(\'备料\'!I6:I'+str(last)+',">0")',
           '=COUNTIF(\'备料\'!T6:T'+str(last)+',"待*")+COUNTIF(\'备料\'!T6:T'+str(last)+',"核*")',
           '=SUM(\'备料\'!S6:S'+str(last)+')','=IF(COUNT(C5:C7)<>3,"核配置",IF(OR(AND(C4<>"Drive",C4<>"S48"),MIN(C5:C7)<0,MAX(C5:C7)>100,SUM(C5:C7)=0,C5<>INT(C5),C6<>INT(C6),C7<>INT(C7)),"核配置",IF(G5>0,"待补价",G6)))'][i-3]
        sh.write_formula(i,6,formula,s,cache)
    validation(sh,'C4',['Drive','S48']);validation(sh,'C5:C7','integer',0,100)
    bar(sh,8,'工程预算区间    /    原项目费率假设，独立于供应商报价')
    for j,(label,k)in enumerate([('较低假设    元','low_cny'),('较高假设    元','high_cny')]):
        x=j*4
        sh.merge_range(9,x,9,x+1,label,cell(False,'id'))
        st=style(font_color=TEAL,bg_color=PALE,bold=True,num_format=MONEY,font_size=14,align='center')
        sh.merge_range(9,x+2,9,x+3,'',st)
        sh.write_formula(9,x+2,"=SUM('预算'!"+'JK'[j]+'6:'+'JK'[j]+str(5+len(tables['Allowance']))+')',st,base[k])
    sh.set_row(9,32)
    sh.merge_range(10,0,10,7,meta['basis']+'  工装按套数另计。两台整机按两份基数估算，未计批量折扣。',cell(False,'warn',wrap=True));sh.set_row(10,39)
    bar(sh,12,'交付表    /    点击名称打开')
    explain=[
      '先按总需求筛选。填库存、采购或随件、起订量、包装、单价、一次费及凭据。调换方案后重新检查报价。',
      '每个袋号只算主紧固件。螺母和垫片在备料中另计。单套位置和单套配件按具体设备分装。',
      '只看数量大于零的图号。工装单列。方管、线槽和导轨按截段核对，母料按采购号计价。',
      '25 种线管的单台毛坯和含损耗备料，整机份数乘在备料页。不要再合并旧 Drive 采购单。',
      '单台下料表。端接余量、首件配作、预制件和成品原线分别处理。',
      '单台 276 行线号。电气和气路按实际端点逐一复核，8 处排气不作管长。',
      '相对旧 C6 工位的替换和删除，只用于核对变更。改版时先核实物料和版号。',
      '按费率和实际加工数量重算。此表只作量级估算。未知现场项目和未定制件须另询。',
      '随项目的料号依据和配套要点。外购件含配件时填随件并注明供方依据。']
    for i,(name,line)in enumerate(zip(TABS[1:],explain),13):
        sh.set_row(i,28)
        sh.merge_range(i,0,i,1,'',cell(i%2,'id'))
        sh.write_url(i,0,"internal:'"+name+"'!A1",style(font_color=NAVY,bg_color=PAPER,bold=True,indent=1,underline=True),name)
        sh.merge_range(i,2,i,7,line,cell(i%2,wrap=True))
    bar(sh,23,'使用边界')
    for i,s in enumerate(['共享工装不随整机自动增购，按现场设置。只选工装时整机台数填 0，托架或量具至少一套。',
      '现场 14 项、安全回路、支承及外购接口仍需实配与确认。价格填入不构成下单、装配合格或动作许可。',
      '依据列填入可追溯文件名和日期。库存不足需采购时，设置包装倍数及最小起订量。随件需有装箱或报价依据。'],24):
        sh.merge_range(i,0,i,7,s,cell(i%2,wrap=True));sh.set_row(i,26)
    sh.print_area(0,0,26,7);sh.fit_to_pages(1,1)
    sh=pages['备料']
    panel(sh,[21,13,44,8,10,10,9,9,12,11,11,12,11,11,13,12,27,11,14,14,37],
        '备料    /    按单一型号汇总','蓝底栏为实填。白色需求为零时不采购。凭据缺失、无效输入与未报价以状态栏为准。采购价按含税人民币填写。',NAVY)
    head=['采购号','分类','型号或规格','单位','Drive','S48','托架','量具','总需求','库存','净缺','处理','起订','包装','单价 元','一次费 元','报价或库存凭据','采购量','金额 元','状态','配套说明']
    table(sh,head,len(data),2);sh.set_h_pagebreaks([5+j*28 for j in range(1,18)])
    for i,r in enumerate(data,5):
        j=i+1;amt=qty(r,selection)
        sh.set_row(i,44)
        for t,key in enumerate(['SKU','分类','名称或规格','单位',*SELECTIONS]):
            x=r[key]if t<4 else float(r[key]);sh.write(i,t,x,cell(i%2,'id'if not t else 'normal',''if t<4 else'General',t==2))
        def literal(k,v,f='General'):sh.write(i,k,v,cell(i%2,'input',f))
        literal(9,0);literal(11,'采购');literal(12,0);literal(13,.5 if r['单位']=='m'else 1)
        literal(14,None,'0.0000');literal(15,0,MONEY);literal(16,None,'')
        def auto(k,f,cache,form='General'):sh.write_formula(i,k,f,cell(i%2,'auto',form),cache)
        auto(8,pick(j),amt)
        auto(10,f'=IF(AND(ISNUMBER(J{j}),J{j}>=0),MAX(0,I{j}-J{j}),I{j})',amt)
        validation_rule=f'AND(ISNUMBER(J{j}),J{j}>=0,ISNUMBER(M{j}),M{j}>=0,ISNUMBER(N{j}),N{j}>0,ISNUMBER(P{j}),P{j}>=0,OR(D{j}="m",AND(INT(J{j})=J{j},INT(M{j})=M{j},INT(N{j})=N{j})))'
        state=(f'=IFERROR(IF(I{j}=0,"未选",IF(NOT({validation_rule}),"核输入",'+
          f'IF(AND(L{j}<>"采购",L{j}<>"随件"),"核处理",IF(OR(K{j}=0,L{j}="随件"),'+
          f'IF(OR(P{j}<>0,ISNUMBER(O{j})),"核附费",IF(LEN(TRIM(Q{j}))<2,"待凭据",IF(K{j}=0,"库存","随件"))),'+
          f'IF(OR(NOT(ISNUMBER(O{j})),O{j}<=0),"待报价",IF(LEN(TRIM(Q{j}))<2,"待凭据","已报价")))))),"核输入")')
        auto(19,state,'待报价'if amt else'未选','')
        auto(17,f'=IFERROR(IF(AND(L{j}="采购",K{j}>0,LEFT(T{j},1)<>"核"),ROUNDUP(MAX(M{j},K{j})/N{j},0)*N{j},0),0)',amt)
        auto(18,f'=IF(T{j}="已报价",ROUND(O{j}*R{j}+P{j},2),0)',0,MONEY)
        sh.write(i,20,r['配套说明'],cell(i%2,wrap=True))
    for c in ['J','M','N','O','P']:validation(sh,c+'6:'+c+str(last),'decimal',.0001 if c in ('N','O')else 0,1e8)
    validation(sh,'L6:L'+str(last),['采购','随件'])
    sh.conditional_format('T6:T'+str(last),{'type':'formula','criteria':'=OR(LEFT(T6,1)="待",LEFT(T6,1)="核")','format':book.add_format({'font_color':BROWN,'bg_color':SUN})})
    sh=pages['分袋']
    bags=tables['Bags'];heads=list(bags[0])
    panel(sh,[12,29,19,10,10,9,9,13,29,48,16,55],'分袋    /    主紧固件','H 列为本批合计用量。Q01 至 Q19 对应 Q26 第 25 页。H 开头为 S48 专用件。',TEAL)
    table(sh,heads[:7]+['本批合计','单套配件',*heads[8:]],len(bags),2)
    for i,row in enumerate(bags,5):
        sh.set_row(i,49)
        for j,key in enumerate(heads):
            v=row[key];sh.write(i,j+int(j>=7),int(v)if 3<=j<7 else v,cell(i%2,'id'if not j else'normal',wrap=j not in range(3,7)))
        sh.write_formula(i,7,pick(i+1,'D'),cell(i%2,'auto','0'),qty(row,selection))
    sh=pages['预算']
    rates=tables['Allowance']
    panel(sh,[26,13,14,14,12,12,10,10,13,16,16,60],'资金量级    /    方案对照','用工程基数乘项目费率。可对比常规和助力两种台数。另列供方报价，不回填本表。',GOLD)
    table(sh,[*list(rates[0])[:8],'选用基数','较低 元','较高 元','计算说明'],len(rates))
    for i,row in enumerate(rates,5):
        j=i+1;amt=qty(row,selection)
        sh.set_row(i,43)
        for k,(name,v)in enumerate(row.items()):
            sh.write(i,k if k<8 else 11,float(v)if 2<=k<=7 else v,cell(i%2,'id'if not k else'normal',wrap=k in (0,8)))
        sh.write_formula(i,8,pick(j),cell(i%2,'auto','General'),amt)
        for a in (0,1):sh.write_formula(i,9+a,f'=I{j}*{"CD"[a]}{j}',cell(i%2,'auto',MONEY),amt*float(row[['较低费率','较高费率'][a]]))
    gathered={}
    for key in ('Drive','S48','Tools'):
        for r in read(OUT.parent.parent/'fabrication/Q26'/key/'Parts.csv'):
            k=r['图号']
            if k not in gathered:gathered[k]=[k,r['名称'],r['材料'],r['工序'],0,0,0,0,'','','',r['采购号'],r['主文件']]
            rec=gathered[k];pos=SELECTIONS.index(key) if key!='Tools' else 2 if k in ('Q26P','Q26S','Q26U')else 3
            rec[4+pos]=int(r['数量']);rec[8+min(pos,2)]=int(r['起页'])
    sh=pages['加工']
    panel(sh,[16,36,18,13,10,10,10,10,12,13,12,12,24,62],'加工件    /    图纸追溯','按整机或工装的图册页码查图。材料与主文件仅供索引，成品公差与表面以后处理完成的图样为准。',NAVY)
    table(sh,['图号','说明','材料','工序','Drive','S48','托架','量具','本批数量','Drive 页','S48 页','工装页','采购号','主文件'],len(gathered))
    for i,row in enumerate(sorted(gathered.values()),5):
        sh.set_row(i,33)
        for j,v in enumerate(row):sh.write(i,j+(j>=8),v,cell(i%2,'id'if not j else'normal',wrap=j in (1,2,12)))
        sh.write_formula(i,8,pick(i+1),cell(i%2,'auto','0'),sum(row[4+j]*selection[k]for j,k in enumerate(SELECTIONS)))
    lists=[('原材',tables['Stock'],[14,41,12,16,19,16,16,16,50,47],45,'单台毛坯与线材。采购量见备料页，避免按两张表重复追加。'),
           ('下料',tables['Cut'],[16,17,20,13,48,16,19,15,29,45,28],52,'每台单列。首件配作只记方法，待实测后填写 CutRecord.csv。'),
           ('线号',tables['Lines'],[14,9,27,27,17,16,17,32,14,18,41,20,26],44,'单台接线。按端点与线号识别，快换 MT 针号按原厂图。'),
           ('差异',tables['Delta'],[25,14,12,12,12,12,95],38,'基准 C6 取自 Drive/Variants.csv。四列均为新数量，不能再与旧采购表叠加。'),
           ('依据',[{k:r[k]for k in ['SKU','名称或规格','条件','依据','配套说明']}for r in data],[24,55,21,69,74],53,'每行按采购号追溯原始依据。配套说明优先采用 Q26。')]
    for name,raw,cols,h,explain in lists:
        sh=pages[name]
        assert len(cols)==len(raw[0]),(name,len(cols),len(raw[0]))
        panel(sh,cols,name+'    /    '+str(len(raw))+' 行',explain,TEAL)
        table(sh,list(raw[0]),len(raw))
        for i,item in enumerate(raw,5):
            sh.set_row(i,h)
            for j,(key,v)in enumerate(item.items()):
                if (key in SELECTIONS or key in ('件数','基线C6','根或芯数')or key.endswith(('_mm','_m')))and v:
                    try:v=float(v)
                    except ValueError:pass
                sh.write(i,j,v,cell(i%2,'id'if j==0 else'normal',wrap=True))
    book.close()
    return base

if __name__=='__main__':print(build())
