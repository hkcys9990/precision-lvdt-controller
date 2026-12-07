from pathlib import Path
import numpy as np

def read_ascii_raw(path):
    s=Path(path).read_text()
    header,values=s.split('Values:\n',1)
    varsection=header.split('Variables:\n',1)[1]
    names=[line.split()[1].lower() for line in varsection.splitlines() if line.strip()]
    n=len(names)
    vals=[]
    for i,line in enumerate(values.splitlines()):
        if not line.strip(): continue
        cols=line.split()
        vals.append(float(cols[-1]))
    array=np.array(vals).reshape((-1,n))
    return {name:array[:,i] for i,name in enumerate(names)}

def operating_point(path):
    return {k:float(v[0]) for k,v in read_ascii_raw(path).items()}
