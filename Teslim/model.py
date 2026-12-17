"""39–64–32–1 MLP. NumPy ile kararlı logit kaybı ve Adam."""
import numpy as np

def initial(seed):
    rng = np.random.default_rng(seed)
    weights = []
    for a,b in [(39,64),(64,32),(32,1)]:
        weights.extend([rng.normal(0,(2/a)**0.5,(a,b)).astype("f"), np.zeros(b,"f")])
    return weights

def forward(x,w):
    h = np.maximum(0,x @ w[0]+w[1])
    k = np.maximum(0,h @ w[2]+w[3])
    return h,k,(k @ w[4]+w[5]).ravel()

def loss(z,y):
    return np.logaddexp(0,(1-2*y)*z)

def optimizer(w):
    return [np.zeros_like(p) for p in w],[np.zeros_like(p) for p in w], [0]

def epoch(x,y,w,seed,state):
    m,v,step = state
    total = 0.
    order = np.random.default_rng(seed).permutation(len(y))
    for start in range(0,len(y),128):
        idx = order[start:start+128]
        a,b = x[idx],y[idx]
        h,k,z = forward(a,w)
        total += float(loss(z,b).sum())
        dz = ((np.exp(-np.logaddexp(0,-z))-b)/len(b))[:,None]
        dk = (dz @ w[4].T)*(k>0)
        dh = (dk @ w[2].T)*(h>0)
        grads = [a.T@dh,dh.sum(0),h.T@dk,dk.sum(0),k.T@dz,dz.sum(0)]
        step[0] += 1
        for p,g,mi,vi in zip(w,grads,m,v):
            mi *= .9
            mi += .1*g
            vi *= .999
            vi += .001*g*g
            p -= .001*(mi/(1-.9**step[0]))/(np.sqrt(vi/(1-.999**step[0]))+1e-8)
    return total/len(y)

def evaluate(data,w):
    x,y = data
    z = forward(x,w)[2]
    tn,fp,fn,tp = np.bincount(2*y.astype(int)+(z>=0),minlength=4).tolist()
    return dict(loss=float(loss(z,y).mean()),accuracy=(tp+tn)/len(y),precision=tp/max(1,tp+fp),
                recall=tp/(tp+fn),f1=2*tp/max(1,2*tp+fp+fn),fpr=fp/(tn+fp),tn=tn,fp=fp,fn=fn,tp=tp)

