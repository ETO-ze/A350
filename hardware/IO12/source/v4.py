"""V4.1.128 assembly data, mounting holes for IO12 without copper pours.
Never rewrite an existing CAD project. Use build.py in a fresh folder.
"""
import json,sys,os,hashlib,collections
from board import *
from build import check,build
def compact(obj):return json.dumps(obj,ensure_ascii=False,separators=(',',':'))
def parse(f):
    for line in f.read_text(encoding='utf8').splitlines():
        if not line.strip():continue
        h,v=line.split('||',1)
        if not v.endswith('|'):raise ValueError(h)
        yield json.loads(h),json.loads(v[:-1]or'null')
def fields(r):
    val=choices[r];mpn,sku,maker,desc,allow=stock[val]
    return {'BOM Code':sku or 'BY-MPN','BOM MPN':mpn,'BOM Maker':maker,
        'BOM Datasheet':ref_url(val),'BOM Vendor':'LCSC' if sku else 'Littelfuse','Value':val}
def revise(f,include_print=True):
    typ='';out=[];high=0;ids={};devices={};attrs={};pins={};templates=[]
    def add(k,v):
        nonlocal high
        high+=1
        ident=hashlib.sha256((k+str(high)+compact(v)).encode()).hexdigest()[:16]
        out.append(({'type':k,'ticket':high,'id':ident},v))
    for h,v in parse(f):
        k=h['type'];key=h.get('id');high=max(high,h.get('ticket',0))
        if k=='DOCHEAD':
            typ=v['docType'];uid=v['uuid'];name=''
            out.append((h,v))
            if typ=='SCH_PAGE':
                out.append(({'type':'CANVAS','ticket':1,'id':'CANVAS'},{'originX':0,'originY':0,'yAxisDirection':'up'}))
            continue
        if v is None:out.append((h,v));continue
        if k=='META':
            name=v.get('title','')
            if typ=='DEVICE':devices[uid]=v['attributes']
        if typ=='SYMBOL':
            if k=='OBJ' and v.get('content')=='blob:56eab000776c877d1322f55b5cf782d47e0f458623dfd2bbcc2fb4c34ddd8233':
                continue  # unreferenced placeholder in engine stock graphics
            if k=='ATTR'and v['key']=='Pin Number':pins[uid,str(v['value'])]=v['parentId']
            if k=='POLY'and name=='DIODE':
                # Pin 1 is always cathode for this part family. LED has a different symbol.
                for pt in v['points']:pt['x']=-pt['x']
        if k=='TEXT':v.setdefault('strikeout',False)
        if typ=='FOOTPRINT'and k=='PAD':
            if v.get('hole')and v.get('num')=='1':v['defaultPad'].update(padType='RECT',radius=0)
            templates.append(v)
        if typ in ('SCH_PAGE','PCB')and k=='ATTR':
            attrs.setdefault(v['parentId'],{})[v['key']]=v
            if v['key']=='Designator' and v.get('value')in parts:ids[v['parentId']]=v['value']
        if typ=='PCB':
            if k=='META':v.setdefault('folder','')
            if k=='PREFERENCE':v.setdefault('preferenceConfig','user')
            if k=='PRIMITIVE':v.setdefault('display',True)
            if k=='LAYER_PHYS':
                layer=json.loads(key)[1]
                if layer in (1,361,2):v['thickness']=mil(1.53 if layer==361 else .035)
            if k=='POLY'and v['layerId']==11:v['width']=4
            if k=='RULE'and '"SAFE","copperThickness1oz"'in key:
                for row in v['ruleContext']['safeSpacing'][0]['content']:
                    for j,q in enumerate(row):row[j]=max(q,7.5)
            if k=='RULE'and '"TRACK","copperThickness1oz"'in key:
                t=v['ruleContext']['track']['content'][0]
                t['stroMin']=max(t['stroMin'],8)
            if k=='RULE'and '"SOLDER"'in key:v['ruleContext'].update(padTopExpan=1.5,padBotExpan=1.5)
            if k=='ATTR'and v['key']=='Designator':
                v.update(valueVisible=False,angle=0,origin='CENTER_MIDDLE',fontSize=45,strokeWidth=6.3)
        out.append((h,v))
    assert set(ids.values())==set(parts)
    if typ=='SCH_PAGE':
        endpoints=set(map(tuple,read(WORK/'coords.json').values()))
        tips=set(map(tuple,read(WORK/'tips.json')))
        nets=collections.defaultdict(list)
        for h,v in out:
            if h['type']=='LINE'and v and v.get('lineGroup')in attrs:
                nets[v['lineGroup']].append((v['startX'],v['startY'],v['endX'],v['endY']))
        for pid,edges in nets.items():
            if 'NET'not in attrs[pid]:continue
            a=attrs[pid]['NET'];x,y,u,v=max(edges,key=lambda t:abs(t[2]-t[0]))
            ends=[e for e in edges if e[2:]in tips]
            if ends:
                (x,y,u,v),=ends
                a.update(x=u,y=v,fontSize=9.5,rotation=0,align='LEFT_MIDDLE' if x<u else 'RIGHT_MIDDLE')
            elif len(edges)==1 and ((x,y)in endpoints and (u,v)not in endpoints and y==v and abs(x-u)==30):
                a.update(x=u,y=v,fontSize=8.6,align='LEFT_MIDDLE' if x<u else 'RIGHT_MIDDLE')
            elif abs(x-u)>35:
                a.update(x=(x+u)/2,y=y+3,rotation=0,fontSize=8.5,align='CENTER_BOTTOM')
            else:a.update(valueVisible=False)
        for pid,r in ids.items():
            a=attrs[pid]
            a['Designator'].update(fontSize=10,fontWeight=True)
            a['Name'].update(value=parts[r]['name'],fontSize=9)
            if r.startswith('J') and len(parts[r]['pins'])==2:
                x,y=read(WORK/'coords.json')[r+'.1']
                a['Designator'].update(x=x-88,y=y+38,fontSize=11,align='LEFT_BOTTOM')
                a['Name'].update(x=x-88,y=y-21,fontSize=10,align='LEFT_TOP')
            for key,val in fields(r).items():
                add('ATTR',dict(a['Symbol'],key=key,value=val,keyVisible=False,valueVisible=False,zIndex=high+1))
            for pin,net in parts[r]['pins'].items():
                if net=='NC':
                    q=pins[a['Symbol']['value'],pin]
                    add('ATTR',dict(a['Symbol'],key='NO_CONNECT',value='yes',parentId=pid+'-'+q,zIndex=high+1))
        for x,y,t,size in read(WORK/'notes.json'):
            add('TEXT',dict(x=x,y=y,value=t,color='#344C60',rotation=0,fontFamily=None,fontSize=size,
                fontWeight=False,italic=False,underline=False,strikeout=False,align='LEFT_BOTTOM',
                fillColor=None,zIndex=high+1,groupId='',locked=False,yAxisDirection='up'))
    elif typ=='PCB':
        for x,y in MOUNTS:
            a=mil(3.2)
            add('PAD',dict(templates[0],centerX=mil(x),centerY=mil(H-y),num='',layerId=12,plated=False,
                hole=dict(holeType='ROUND',width=a,height=a),defaultPad=dict(padType='ELLIPSE',width=a,height=a),
                topPasteExpansion=-1000,bottomPasteExpansion=-1000,topSolderExpansion=2,bottomSolderExpansion=2,
                netName='',zIndex=-1,partitionId=''))
        if include_print:
            from legends import apply
            apply(add,ids,attrs)
    else:raise ValueError(typ)
    for pid,r in ids.items():
        devices[attrs[pid]['Device']['value']].update(fields(r))
    f.write_text(''.join(compact(h)+'||'+(''if v is None else compact(v))+'|\n' for h,v in out),encoding='utf8',newline='\n')
def generate(tag,include_print=True):
    if not tag.isalnum():raise ValueError(tag)
    q,pr=build(tag)
    assert q['netcheck']['match']and not q['intent']['errors'] and not q['erc']['errors'] and not q['lint']['errors']
    assert not q['drc']['findings'] and not q['validate']['errors']
    for f in [*pr.glob('sch/*/*.esch2'),*pr.glob('pcb/*.epcb2')]:revise(f,include_print)
    check(pr,'normalized')
    js="const q=require(process.env.EPRJ3_ENGINE+'/scripts/lib/lint.js').lintProject(process.argv[1]); console.log(JSON.stringify(q))"
    q=json.loads(subprocess.check_output(['node','-e',js,str(pr)],encoding='utf8'))
    dump(pr.parent/'lint-final.json',q)
    assert not q['findings'],q['findings'][:4]
    print('Final normalized schematic lint',q['score'])
    print('Generated and validated v4 sources',tag)
if __name__=='__main__':generate(sys.argv[1],'--plain' not in sys.argv)
