#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Ortak veri setini yükleme ve doğrulama yardımcısı (isteğe bağlı).

Yalnızca numpy ve pandas gerektirir. Ölçekleme parametreleri
ortak_yapilandirma.json dosyasından okunur; yeniden HESAPLANMAZ.

Örnek:
    from veri_yukle import yapilandirma, bolumu_yukle
    cfg = yapilandirma()
    X_tr, y_tr, df_tr = bolumu_yukle("train", cfg)   # X: (40000, 39) float32, y: 0/1 float32
    X_va, y_va, _ = bolumu_yukle("val", cfg)          # yalnızca sunucuda kullanılır
    X_te, y_te, _ = bolumu_yukle("test", cfg)         # yalnızca sunucuda kullanılır

Komut satırı:  python veri_yukle.py   (sağlama toplamlarını ve sınıf sayılarını denetler)
"""
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd

KOK = Path(__file__).resolve().parent


def yapilandirma(yol=KOK / "ortak_yapilandirma.json"):
    with open(yol, encoding="utf-8") as f:
        return json.load(f)


def _sha256(yol):
    h = hashlib.sha256()
    with open(yol, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def butunlugu_dogrula(cfg=None):
    """Veri dosyalarının SHA-256 değerlerini yapılandırmadakilerle karşılaştırır."""
    cfg = cfg or yapilandirma()
    sorun = []
    for bolum, goreli in cfg["dataset"]["files"].items():
        if _sha256(KOK / goreli) != cfg["dataset"]["sha256"][bolum]:
            sorun.append(goreli)
    if sorun:
        raise ValueError("Değiştirilmiş ya da bozuk veri dosyası: " + ", ".join(sorun))
    return True


def olcekle(X, cfg=None):
    """Ham özellik matrisine ortak z-skor ölçeklemesini uygular (sütun sırası cfg'deki gibi)."""
    cfg = cfg or yapilandirma()
    p = cfg["preprocessing"]
    mean = np.array([p["mean"][f] for f in p["features"]], dtype=np.float64)
    scale = np.array([p["scale"][f] for f in p["features"]], dtype=np.float64)
    return (np.asarray(X, dtype=np.float64) - mean) / scale


def bolumu_yukle(bolum, cfg=None, olceklensin=True):
    """bolum: 'train' | 'val' | 'test'. Dönüş: (X float32, y float32, DataFrame)."""
    cfg = cfg or yapilandirma()
    # round_trip: değerler dosyadaki metnin tam karşılığı olarak okunur
    df = pd.read_csv(KOK / cfg["dataset"]["files"][bolum], float_precision="round_trip")
    feats = cfg["preprocessing"]["features"]
    X = df[feats].to_numpy(dtype=np.float64)
    if olceklensin:
        X = olcekle(X, cfg)
    y = df[cfg["dataset"]["label_column"]].to_numpy(dtype=np.float32)
    return X.astype(np.float32), y, df


if __name__ == "__main__":
    cfg = yapilandirma()
    butunlugu_dogrula(cfg)
    print("SHA-256 denetimi: TAMAM")
    for b in ("train", "val", "test"):
        X, y, _ = bolumu_yukle(b, cfg)
        print(f"{b:5s}: X={X.shape}  Normal(0)={int((y == 0).sum())}  Saldırı(1)={int((y == 1).sum())}")
    print("input_dim =", cfg["preprocessing"]["input_dim"])
