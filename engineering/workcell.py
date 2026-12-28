"""Single eight-group STEP, assembled from the published STEP documents.
Placement, local geometry, names and imported colours are retained in XDE.
"""
from .stand_check import UNITS
from .stand import DEST,ROOT
from .export import *
from OCP.STEPCAFControl import STEPCAFControl_Reader
from OCP.TDF import TDF_LabelSequence,TDF_Label
import zipfile
def document():
    doc=TDocStd_Document(TCollection_ExtendedString('MDTV-XCAF'))
    return doc,XCAFDoc_DocumentTool.ShapeTool_s(doc.Main())
def load(file,doc):
    r=STEPCAFControl_Reader();r.SetNameMode(True);r.SetColorMode(True)
    if r.ReadFile(str(file))!=IFSelect_RetDone or not r.Transfer(doc):raise IOError(file)
def labels(st,parent=None):
    seq=TDF_LabelSequence()
    if parent is None:st.GetFreeShapes(seq)
    else:st.GetComponents_s(parent,seq)
    return [seq.Value(i+1)for i in range(seq.Length())]
def ref(st,lab):
    if not st.IsReference_s(lab):return lab
    u=TDF_Label()
    if not st.GetReferredShape_s(lab,u):raise ValueError()
    return u
def labelname(lab):
    n=TDataStd_Name()
    if not lab.FindAttribute(TDataStd_Name.GetID_s(),n):return ''
    return n.Get().ToExtString()
def signature(st,labs):
    return [(labelname(ref(st,l)),bbox(st.GetShape_s(l)),props(st.GetShape_s(l))[0])for l in labs]
def join(units,stem,title,prefix,folder,register,expected,*,skip=None,note=''):
    silent()
    build=ROOT/'build'/'stand';build.mkdir(parents=True,exist_ok=True)
    dest=build/(stem+'.step')
    doc,st=document();root=st.NewShape()
    skip=skip or {}
    TDataStd_Name.Set_s(root,TCollection_ExtendedString(title))
    names={};checks={};files={}
    for i,(key,(file,n))in enumerate(units.items(),1):
        path=ROOT/file;files[key]=hashlib.sha256(path.read_bytes()).hexdigest()
        prev={l.Tag()for l in labels(st)}
        load(path,doc)
        nodes=[l for l in labels(st)if l.Tag()not in prev]
        assert len(nodes)==n,(key,n,len(nodes))
        if key in skip:
            remove={labelname(ref(st,l))for l in nodes}&set(skip[key])
            assert remove==set(skip[key])
            retired=set()
            for l in nodes.copy():
                if labelname(ref(st,l))in remove:
                    # A located part may be a one-child assembly. Its shape
                    # becomes a free root after its last occurrence is removed.
                    retired.update(ref(st,ch).Tag()for ch in labels(st,l))
                    nodes.remove(l)
                    if not st.RemoveShape(l,True):raise ValueError(('remove',key,l.Tag()))
            # Only direct children of explicitly retired components are
            # eligible. Shared definitions (for example the second K17)
            # remain referenced and must never be removed.
            for l in labels(st):
                if l.Tag()in retired:
                    if labels(st,l)or not st.RemoveShape(l,True):raise ValueError(('orphan',key,l.Tag()))
            assert len(nodes)+len(remove)==n
        name=prefix+'-%02d-%s'%(i,key)
        names[name]=signature(st,nodes)
        part=st.NewShape()
        TDataStd_Name.Set_s(part,TCollection_ExtendedString(name))
        for l in nodes:
            x=st.AddComponent(part,l,TopLoc_Location())
            TDataStd_Name.Set_s(x,TCollection_ExtendedString(labelname(l)))
        l=st.AddComponent(root,part,TopLoc_Location())
        TDataStd_Name.Set_s(l,TCollection_ExtendedString(name))
        print('Unit',name,len(nodes),flush=True)
    st.UpdateAssemblies()
    assert len(labels(st))==1
    wr=STEPCAFControl_Writer();wr.SetColorMode(True);wr.SetNameMode(True)
    if not wr.Transfer(doc,STEPControl_AsIs)or wr.Write(str(dest))!=IFSelect_RetDone:raise IOError(dest)
    chk,st=document()
    load(dest,chk)
    top,=labels(st)
    assert labelname(top)==title
    solid=st.GetShape_s(top)
    if not valid(solid,False):raise ValueError('invalid topology')
    solids=len(list(sub(solid)));assert solids==expected,(solids,expected)
    for l in labels(st,top):
        part=ref(st,l);key=labelname(part)
        cur=signature(st,labels(st,part))
        errors=[];dv=[]
        for (n,b,v),(n1,b1,v1)in zip(names[key],cur,strict=True):
            assert n==n1,(n,n1)
            errors.append(float(np.max(np.abs(b-b1))))
            dv.append(abs(v-v1))
            assert dv[-1]<=max(.002,abs(v)*1e-5),(key,n,dv[-1])
        assert max(errors)<.001,(key,max(errors))
        checks[key]=dict(count=len(cur),max_BB_delta_mm=round(max(errors),7),max_abs_volume_delta_mm3=round(max(dv),7))
        print('Checked',key,checks[key],flush=True)
    assert len(checks)==len(units)
    z=folder/(dest.name+'.zip');raw=dest.read_bytes()
    entry=zipfile.ZipInfo(dest.name,(2026,12,28,0,0,0))
    with zipfile.ZipFile(z,'w')as f:f.writestr(entry,raw,compress_type=zipfile.ZIP_DEFLATED,compresslevel=8)
    with zipfile.ZipFile(z,'r')as f:
        assert f.testzip()is None and f.read(dest.name)==raw
    record=dict(file=z.name,bytes=z.stat().st_size,step_sha256=hashlib.sha256(raw).hexdigest(),solids=solids,
                name=title,BB_mm=bbox(solid).round(4).tolist(),checks=checks,inputs=files,
                note='Each child name, bounding box and volume re-read against its source. Includes nominal envelopes. No physical tests.'+note)
    if skip:record.update(excluded=skip)
    (folder/register).write_text(json.dumps(record,indent=2)+'\n',encoding='utf8',newline='\n')
    print(dest.name,len(raw),z.name,z.stat().st_size,solids)
    return record
def make():
    units={key:('support/A350-Support.step',194) if key=='Support'else
           ('wiring/Transfer/A350-Transfer.step',95)if key=='Transfer'else UNITS[key]
           for key in ['Arm','Dress','Support','DC','Air','Tubes','Field','Transfer']}
    join(units,'A350-Workcell','A350-P1-CELL','P1',DEST,'Workcell.json',1896)
if __name__=='__main__':make()
