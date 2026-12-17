"""Ders deneyleri. Çalıştırma ayrıntıları README.md dosyasındadır."""
import os
os.environ["OPENBLAS_NUM_THREADS"]="1"
os.environ["OMP_NUM_THREADS"]="1"
os.environ["FLWR_TELEMETRY_ENABLED"]="0"
import argparse,csv,hashlib,json,multiprocessing as mp,platform,ssl,struct,tempfile,time
from pathlib import Path
import numpy as np
from model import initial,epoch,optimizer,evaluate
from security import pki,server_context,connect,login,verify,send,recv
from wire import listener,recorder

BASE=Path(__file__).resolve().parent
OUT=BASE/"sonuclar"
SHAPES=[(39,64),(64,),(64,32),(32,),(32,1),(1,)]
SIZE=sum(int(np.prod(shape)) for shape in SHAPES)*4

def pack(w):
    return b"MLP1"+b"".join(t.astype("<f4",copy=False).tobytes() for t in w)

def unpack(data):
    if len(data)!=SIZE+4 or data[:4]!=b"MLP1":
        raise ValueError("Geçersiz model")
    offset=4
    weights=[]
    for shape in SHAPES:
        n=int(np.prod(shape))
        a=np.frombuffer(data,dtype="<f4",offset=offset,count=n).reshape(shape).copy()
        if not np.isfinite(a).all():
            raise ValueError("Sonlu olmayan ağırlık")
        weights.append(a)
        offset+=4*n
    return weights

def dataset(path):
    for line in (path/"SHA256SUMS.txt").read_text().splitlines():
        digest,relative=line.split(maxsplit=1)
        if hashlib.sha256((path/relative).read_bytes()).hexdigest()!=digest:
            raise ValueError(relative)
    cfg=json.loads((path/"ortak_yapilandirma.json").read_text(encoding="utf8"))
    p=cfg["preprocessing"]
    features=p["features"]
    mean=np.array([p["mean"][f] for f in features])
    scale=np.array([p["scale"][f] for f in features])
    sections={}
    for name,relative in cfg["dataset"]["files"].items():
        with (path/relative).open(encoding="utf-8-sig",newline="") as src:
            reader=csv.reader(src)
            header=next(reader)
            indexes=[header.index(f) for f in features]
            target=header.index("label")
            x,y=[],[]
            for row in reader:
                x.append([float(row[i]) for i in indexes])
                y.append(int(row[target]))
            sections[name]=(((np.asarray(x)-mean)/scale).astype("f"),np.array(y,"f"))
    return sections

def partition(train,seed,non_iid,path):
    x,y=train
    rng=np.random.default_rng(seed)
    groups=[rng.permutation(np.flatnonzero(y==label)) for label in (0,1)]
    positions=[0,0]
    counts=[]
    for i in range(1,5):
        normal=2000*i if non_iid else 5000
        rows=[]
        for label,n in enumerate([normal,10000-normal]):
            start=positions[label]
            rows.extend(groups[label][start:start+n])
            positions[label]+=n
        labels=y[rows]
        np.savez(path/f"client{i}.npz",x=x[rows],y=labels)
        counts.append([int(sum(labels==0)),int(sum(labels==1))])
    return counts

def client(i,port,ca,key,shard,seed,rate):
    with np.load(shard) as local:
        x,y=local["x"],local["y"]
    if i==1 and rate:
        positives=np.flatnonzero(y==1)
        chosen=np.random.default_rng([seed,91]).permutation(positives)
        y[chosen[:round(rate*len(chosen))]]=0
    with connect(port,ca) as sock:
        if login(sock,i,key)!="OK":
            raise PermissionError(i)
        for r in range(1,11):
            w=unpack(recv(sock))
            cost=epoch(x,y,w,[seed,i,r],optimizer(w))
            send(sock,struct.pack("!Id",len(y),cost)+pack(w))

def save_json(path,obj):
    path.write_text(json.dumps(obj,ensure_ascii=False,indent=2),encoding="utf8")

def auth_tests(path,registry):
    import threading
    log=[]
    for name,i,key_id,revoke,bad_ca in [
        *((f"registered-{j}",j,j,False,False) for j in range(1,5)),
        ("unknown",5,5,False,False),("wrong-key",1,2,False,False),
        ("revoked",4,4,True,False),("wrong-ca",1,1,False,True)]:
        allowed=registry.copy()
        if revoke:
            del allowed[i]
        row=dict(test=name,identity=i)
        with listener() as listen:
            port=listen.getsockname()[1]
            def serve():
                with listen.accept()[0] as raw:
                    try:
                        with server_context(path).wrap_socket(raw,server_side=True) as sock:
                            row["server"]=verify(sock,allowed)[1]
                            row["tls"]=sock.version()
                    except ssl.SSLError as err:
                        row["server"]=str(err)
            t=threading.Thread(target=serve)
            t.start()
            try:
                with connect(port,path/("other.pem" if bad_ca else "ca.pem")) as sock:
                    row["client"]=login(sock,i,(path/f"{key_id}.key").read_bytes())
            except ssl.SSLCertVerificationError as err:
                row["client"]=str(err)
            t.join()
        expected=("DENIED_UNREGISTERED" if revoke or i==5 else "DENIED_SIGNATURE" if i!=key_id else "OK")
        assert ("CERTIFICATE_VERIFY_FAILED" in row["client"] if bad_ca else row["server"]==row["client"]==expected)
        log.append(row)
    save_json(OUT/"kimlik.json",log)

def run(name,seed,rate,data,path,registry):
    from flwr.server.strategy.aggregate import aggregate
    tag=f"{name}_{seed}_{int(rate*100)}"
    w=initial(seed)
    np.savez(OUT/f"init_{seed}.npz",*w)
    history=[]
    sessions=[]
    rounds=[]
    sent=received=0
    counts=[]
    started=time.perf_counter()
    if name=="E1":
        state=optimizer(w)
        for r in range(1,11):
            cost=epoch(*data["train"],w,[seed,0,r],state)
            history.append(dict(round=r,train_loss=cost,**evaluate(data["val"],w)))
            rounds.append(pack(w))
    else:
        counts=partition(data["train"],seed,name=="E4",path)
        tls=name!="E2"
        capture=seed==42 and name in ("E2","E3")
        with listener() as listen:
            port=listen.getsockname()[1]
            capture_port,bridge=recorder(port,OUT/"ag"/name) if capture else (port,None)
            processes=[]
            sockets={}
            try:
                for i in range(1,5):
                    args=(i,capture_port if i==1 else port,path/"ca.pem" if tls else None,
                          (path/f"{i}.key").read_bytes(),path/f"client{i}.npz",seed,rate)
                    proc=mp.Process(target=client,args=args)
                    proc.start()
                    processes.append(proc)
                ctx=server_context(path)
                for _ in processes:
                    sock=listen.accept()[0]
                    sock.settimeout(120)
                    if tls:
                        sock=ctx.wrap_socket(sock,server_side=True)
                    i,status=verify(sock,registry)
                    if status!="OK" or i in sockets:
                        sock.close()
                        raise PermissionError(i)
                    sockets[i]=sock
                    sessions.append(dict(id=i,status=status,tls=sock.version() if tls else "plain",
                                         cipher=sock.cipher()[0] if tls else None))
                for r in range(1,11):
                    payload=pack(w)
                    for sock in sockets.values():
                        send(sock,payload)
                        sent+=4+len(payload)
                    models=[]
                    costs=[]
                    for i in range(1,5):
                        update=recv(sockets[i])
                        received+=4+len(update)
                        n,cost=struct.unpack("!Id",update[:12])
                        if n!=sum(counts[i-1]):
                            raise ValueError("Geçersiz örnek sayısı")
                        models.append((unpack(update[12:]),n))
                        costs.append(cost)
                    if name=="E6":
                        w=[np.median(np.stack(tensors),axis=0) for tensors in zip(*(a for a,n in models))]
                    else:
                        w=aggregate(models)
                    rounds.append(pack(w))
                    history.append(dict(round=r,train_loss=float(np.mean(costs)),**evaluate(data["val"],w)))
            finally:
                for sock in sockets.values():
                    sock.close()
                for proc in processes:
                    proc.join(8)
                    if proc.is_alive():
                        proc.terminate()
                        proc.join()
                if bridge:
                    bridge.join(10)
            assert all(p.exitcode==0 for p in processes)
    seconds=time.perf_counter()-started
    np.savez_compressed(OUT/f"{tag}_models.npz",rounds=np.stack([np.frombuffer(v[4:],'<f4') for v in rounds]))
    result=dict(name=name,seed=seed,rate=rate,partition=counts,seconds=seconds,sent=sent,received=received,
                sessions=sessions,history=history,test=evaluate(data["test"],w))
    save_json(OUT/f"{tag}.json",result)
    print(tag,round(seconds,2),flush=True)

def main():
    global OUT
    parser=argparse.ArgumentParser()
    parser.add_argument("--data",type=Path,default=BASE.parent/"FL_TLS_Ortak_Veri_v1")
    parser.add_argument("--quick",action="store_true",help="Yalnızca E3, tohum 42 ve kimlik testleri")
    parser.add_argument("--out",type=Path,help="Yeni koşu için sonuç klasörü")
    args=parser.parse_args()
    OUT=args.out or BASE/("canli_demo" if args.quick else "yeni_sonuclar")
    OUT.mkdir(exist_ok=True,parents=True)
    data=dataset(args.data)
    import importlib.metadata as md
    save_json(OUT/"ortam.json",dict(python=platform.python_version(),os=platform.platform(),cpu=platform.processor(),
              cores=os.cpu_count(),tls=ssl.OPENSSL_VERSION,packages={k:md.version(k) for k in ("numpy","flwr","cryptography")}))
    with tempfile.TemporaryDirectory() as tmp:
        path=Path(tmp)
        registry=pki(path)
        (OUT/"sunucu.crt").write_bytes((path/"server.pem").read_bytes())
        (OUT/"ders-ca.crt").write_bytes((path/"ca.pem").read_bytes())
        auth_tests(path,registry)
        jobs=[("E1",42,0),("E2",42,0)]
        for seed in (42,43,44):
            jobs.extend((name,seed,rate) for name,rates in [("E3",[0]),("E4",[0]),("E5",[.3,.6,1]),("E6",[0,.3,.6,1])] for rate in rates)
        for job in ([("E3",42,0)] if args.quick else jobs):
            run(*job,data,path,registry)

if __name__=="__main__":
    main()

