"""Kaydedilmiş yükleri bağımsız olarak ayrıştırır. Model ve TLS kayıt sınırlarını doğrular."""
from pathlib import Path
import json,struct,hashlib,csv

def inspect(root):
    rows=[]
    for mode in ("E2","E3"):
        folder=root/mode
        index=json.loads((folder/"index.json").read_text())
        for direction in ("up","down"):
            raw=(folder/(direction+".bin")).read_bytes()
            assert len(raw)==sum(e["size"] for e in index["events"] if e["direction"]==direction)
            pos=0
            while pos<len(raw):
                if mode=="E3":
                    kind,legacy,n=struct.unpack_from("!BHH",raw,pos)
                    start=pos+5
                    name={20:"ChangeCipherSpec",21:"Alert",22:"Handshake",23:"TLSCiphertext"}[kind]
                    if kind==22:
                        name+={1:" ClientHello",2:" ServerHello"}.get(raw[start],"")
                    info=f"legacy_record_version=0x{legacy:04x}"
                else:
                    n=struct.unpack_from("!I",raw,pos)[0]
                    start=pos+4
                    body=raw[start:start+n]
                    if body.startswith(b"MLP1"):
                        name,info="global model",f"first_weight={struct.unpack_from('<f',body,4)[0]:.8f}"
                    elif body[12:16]==b"MLP1":
                        name="local model"
                        count,cost=struct.unpack_from("!Id",body)
                        info=f"n={count}, loss={cost:.6f}"
                    else:
                        name="auth"
                        info="nonce / signature / decision"
                assert start+n<=len(raw)
                rows.append([mode,direction,pos,n,name,info])
                pos=start+n
    with (root/"kayitlar.csv").open("w",newline="",encoding="utf-8-sig") as out:
        w=csv.writer(out)
        w.writerow(["deney","yön","akış ofseti","içerik bayt","tür","çözümleme"])
        w.writerows(rows)
    return rows

if __name__=="__main__":
    inspect(Path(__file__).resolve().parent/"sonuclar/ag")

