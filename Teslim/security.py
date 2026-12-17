"""Kısa ömürlü yerel PKI ve tek kullanımlık istemci imza sınaması."""
import os, ssl, struct, socket
from datetime import datetime,timedelta,timezone
from cryptography import x509
from cryptography.x509.oid import NameOID, ExtendedKeyUsageOID
from cryptography.hazmat.primitives import hashes,serialization
from cryptography.hazmat.primitives.asymmetric import ec,ed25519
from cryptography.exceptions import InvalidSignature

def certificate(name,key,issuer=None,signer=None):
    dn=x509.Name([x509.NameAttribute(NameOID.COMMON_NAME,name)])
    now=datetime.now(timezone.utc)
    b=(x509.CertificateBuilder().subject_name(dn).issuer_name(issuer.subject if issuer else dn)
       .public_key(key.public_key()).serial_number(x509.random_serial_number())
       .not_valid_before(now-timedelta(minutes=1)).not_valid_after(now+timedelta(days=1))
       .add_extension(x509.BasicConstraints(ca=issuer is None,path_length=None),True))
    if issuer:
        b=b.add_extension(x509.SubjectAlternativeName([x509.DNSName("localhost")]),False)
        b=b.add_extension(x509.ExtendedKeyUsage([ExtendedKeyUsageOID.SERVER_AUTH]),False)
    return b.sign(signer or key,hashes.SHA256())

def pki(path):
    ca=ec.generate_private_key(ec.SECP256R1())
    root=certificate("Ders CA",ca)
    key=ec.generate_private_key(ec.SECP256R1())
    cert=certificate("localhost",key,root,ca)
    pem=serialization.Encoding.PEM
    (path/"ca.pem").write_bytes(root.public_bytes(pem))
    (path/"other.pem").write_bytes(certificate("Farklı CA",ec.generate_private_key(ec.SECP256R1())).public_bytes(pem))
    (path/"server.pem").write_bytes(cert.public_bytes(pem))
    (path/"server.key").write_bytes(key.private_bytes(pem,serialization.PrivateFormat.PKCS8,serialization.NoEncryption()))
    registry={}
    for i in range(1,6):
        private=ed25519.Ed25519PrivateKey.generate()
        (path/f"{i}.key").write_bytes(private.private_bytes_raw())
        if i<=4:
            registry[i]=private.public_key()
    return registry

def server_context(path):
    ctx=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    ctx.minimum_version=ssl.TLSVersion.TLSv1_3
    ctx.load_cert_chain(path/"server.pem",path/"server.key")
    return ctx

def connect(port,ca=None):
    sock=socket.create_connection(("127.0.0.1",port),timeout=120)
    if ca:
        ctx=ssl.create_default_context(cafile=str(ca))
        ctx.minimum_version=ssl.TLSVersion.TLSv1_3
        try:
            return ctx.wrap_socket(sock,server_hostname="localhost")
        except Exception:
            sock.close()
            raise
    return sock

def read(sock,n):
    data=bytearray()
    while len(data)<n:
        part=sock.recv(n-len(data))
        if not part:
            raise EOFError("Bağlantı kapandı")
        data.extend(part)
    return bytes(data)

def send(sock,data):
    sock.sendall(struct.pack("!I",len(data))+data)

def recv(sock,limit=65536):
    n=struct.unpack("!I",read(sock,4))[0]
    if n>limit:
        raise ValueError("Çerçeve sınırı aşıldı")
    return read(sock,n)

def login(sock,i,key):
    challenge=recv(sock)
    private=ed25519.Ed25519PrivateKey.from_private_bytes(key)
    send(sock,bytes([i])+private.sign(challenge+bytes([i])))
    return recv(sock).decode()

def verify(sock,registry):
    challenge=b"FL-AUTH-1"+os.urandom(32)
    send(sock,challenge)
    payload=recv(sock,65)
    i=payload[0]
    status="OK"
    if i not in registry:
        status="DENIED_UNREGISTERED"
    else:
        try:
            registry[i].verify(payload[1:],challenge+bytes([i]))
        except InvalidSignature:
            status="DENIED_SIGNATURE"
    send(sock,status.encode())
    return i,status

