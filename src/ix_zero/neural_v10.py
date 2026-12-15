"""From-scratch NumPy/custom/PyTorch search guidance.

The custom engine implements the gradient of a bounded MLP explicitly. The
PyTorch backend accepts the same parameter tensors, performs autograd, and
returns them to the custom engine. No pretrained weights, network requests,
serialized executable code, or hidden target labels. Lazy optional imports.
"""
from .capability_v10 import OPS, expand


def task_features(train):
    import numpy as np
    rows=[]
    for x,y in train:
        h,w=len(x),len(x[0]);a,b=len(y),len(y[0]);sx={v for r in x for v in r};sy={v for r in y for v in r}
        rows.append([h/30,w/30,a/30,b/30,len(sx)/10,len(sy)/10,
                     (a-h)/30,(b-w)/30,float((h,w)==(a,b)),float((h,w)==(b,a)),
                     float(sx==sy),sum(v==0 for r in x for v in r)/(h*w),
                     sum(v==0 for r in y for v in r)/(a*b)])
    return np.asarray(rows,dtype=np.float64).mean(axis=0)


def design(train,programs,library):
    import numpy as np
    base=task_features(train);features=[]
    for p in programs:
        ops=expand(p,library);f=[len(ops)/6,len(p)/3]
        f.extend(ops.count(o)/6 for o in OPS)
        f.extend(float(bool(ops) and ops[0]==o) for o in OPS)
        f.extend(float(bool(ops) and ops[-1]==o) for o in OPS)
        features.append(np.concatenate((base,np.asarray(f,dtype=np.float64))))
    return np.stack(features)


class CustomMLP:
    def __init__(self,width,hidden=16,seed=0):
        import numpy as np
        if not 1<=width<=256 or not 1<=hidden<=64:raise ValueError('network size')
        rng=np.random.default_rng(seed)
        self.params=[rng.normal(0,.15,(width,hidden)),np.zeros(hidden),rng.normal(0,.15,(hidden,1)),np.zeros(1)]
        self.steps=0;self.rows=0
    def logits(self,x):
        import numpy as np
        a,b,c,d=self.params
        return (np.tanh(x@a+b)@c+d).ravel()
    def train(self,x,y,*,steps=20,lr=.15):
        import numpy as np
        if not 1<=steps<=1000 or not 0<lr<=1 or not len(x) or len(x)!=len(y):raise ValueError('training bounds')
        y=np.asarray(y,dtype=np.float64).reshape(-1,1)
        if not np.isin(y,[0,1]).all():raise ValueError('binary labels')
        for _ in range(steps):
            a,b,c,d=self.params;h=np.tanh(x@a+b);z=h@c+d
            e=(1/(1+np.exp(-np.clip(z,-50,50)))-y)/len(x)
            dh=(e@c.T)*(1-h*h)
            grads=[x.T@dh,dh.sum(axis=0),h.T@e,e.sum(axis=0)]
            self.params=[p-lr*g for p,g in zip(self.params,grads)]
            self.steps+=1;self.rows+=len(x)
        return self
    def state(self):return [p.tolist() for p in self.params]
    def restore(self,state):
        import numpy as np
        values=[np.asarray(p,dtype=np.float64) for p in state]
        if len(values)!=4 or any(v.shape!=p.shape or not np.isfinite(v).all() for v,p in zip(values,self.params)):raise ValueError('invalid network tensors')
        self.params=[p.copy() for p in values];return self
    def rank(self,train,programs,library):
        values=self.logits(design(train,programs,library))
        return tuple(p for _,p in sorted(zip(values.tolist(),programs),key=lambda z:(-round(z[0],10),len(z[1]),z[1])))


def torch_train(model,x,y,*,steps=20,lr=.15):
    import numpy as np
    import torch
    if not 1<=steps<=1000 or not 0<lr<=1 or not len(x) or len(x)!=len(y) or not np.isin(y,[0,1]).all():raise ValueError('training bounds')
    t=[torch.tensor(v,dtype=torch.float64,device='cpu',requires_grad=True) for v in model.params]
    xx=torch.tensor(x,dtype=torch.float64,device='cpu');yy=torch.tensor(y,dtype=torch.float64,device='cpu').reshape(-1,1)
    opt=torch.optim.SGD(t,lr=lr)
    for _ in range(steps):
        opt.zero_grad();a,b,c,d=t;z=torch.tanh(xx@a+b)@c+d
        torch.nn.functional.binary_cross_entropy_with_logits(z,yy).backward();opt.step()
    # Cross-backend tensor transfer, not three separate networks.
    model.params=[v.detach().numpy().copy() for v in t]
    model.steps+=steps;model.rows+=steps*len(x)
    return model
