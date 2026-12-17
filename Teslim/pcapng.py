"""Gerçek akış kayıtlarını Wireshark Upper PDU biçimine aktarır (LINKTYPE 252)."""
import json,socket,struct
from pathlib import Path
from evidence import inspect

def padded(data):
    return data+bytes(-len(data)%4)

def block(kind,body):
    size=12+len(body)
    return struct.pack("<II",kind,size)+body+struct.pack("<I",size)

def option(tag,data):
    return struct.pack("!HH",tag,len(data))+padded(data)

def export(root):
    rows=inspect(root)
    for mode in ("E2","E3"):
        folder=root/mode
        index=json.loads((folder/"index.json").read_text())
        streams={d:(folder/(d+".bin")).read_bytes() for d in ("up","down")}
        packets=[]
        for m,d,pos,n,name,description in rows:
            if m!=mode:
                continue
            end=pos+n+(5 if mode=="E3" else 4)
            event=next(e for e in index["events"] if e["direction"]==d and e["offset"]<=end-1<e["offset"]+e["size"])
            stamp=event["ns"]//1000
            tags=option(12,b"tls" if mode=="E3" else b"data")
            for tag in (20,21):
                tags+=option(tag,socket.inet_aton(index["host"]))
            tags+=option(24,struct.pack("!I",2)) # PT_TCP
            tags+=option(26 if d=="up" else 25,struct.pack("!I",index["front"]))
            payload=tags+bytes(4)+streams[d][pos:end]
            body=struct.pack("<IIIII",0,stamp>>32,stamp&0xffffffff,len(payload),len(payload))+padded(payload)
            packets.append((stamp,block(6,body)))
        with (folder/(mode+".pcapng")).open("wb") as f:
            f.write(block(0x0a0d0d0a,struct.pack("<IHHq",0x1a2b3c4d,1,0,-1)))
            f.write(block(1,struct.pack("<HHI",252,0,65535)))
            for _,packet in sorted(packets,key=lambda item:item[0]):
                f.write(packet)

if __name__=="__main__":
    export(Path(__file__).resolve().parent/"sonuclar/ag")

