"""Tek laboratuvar bağlantısının gerçek TCP yüklerini iki yönde kaydeder."""
import json,socket,threading,time
from pathlib import Path

def listener():
    sock=socket.socket()
    sock.bind(("127.0.0.1",0))
    sock.listen(8)
    sock.settimeout(120)
    return sock

def recorder(target,directory):
    directory.mkdir(parents=True,exist_ok=True)
    front=listener()
    port=front.getsockname()[1]
    def bridge():
        with front,front.accept()[0] as client,socket.create_connection(("127.0.0.1",target)) as server:
            events=[]
            def copy(src,dst,direction):
                with (directory/(direction+".bin")).open("wb") as out:
                    while chunk:=src.recv(65536):
                        events.append(dict(ns=time.time_ns(),direction=direction,offset=out.tell(),size=len(chunk)))
                        out.write(chunk)
                        dst.sendall(chunk)
                dst.shutdown(socket.SHUT_WR)
            thread=threading.Thread(target=copy,args=(client,server,"up"))
            thread.start()
            copy(server,client,"down")
            thread.join()
            (directory/"index.json").write_text(json.dumps(dict(host="127.0.0.1",front=port,server=target,events=events),indent=2))
    t=threading.Thread(target=bridge,daemon=True)
    t.start()
    return port,t

