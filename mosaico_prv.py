"""Mosaico de conferência do PRV_DA: cortes axiais com pericárdio, câmaras do MOOSE, PRV e, se houver, uma referência.

Os cortes saem em convenção radiológica (direita do paciente à esquerda da imagem), de cima para baixo.

Uso: python mosaico_prv.py --tc ct.nii.gz --camaras MOOSE.nii.gz --pericardio peri.nii.gz --prv PRV.nii.gz
       --saida mosaico.png [--referencia outra.nii.gz] [--passo 4] [--janela 400 --nivel 40]
"""
import sys

sys.stdout.reconfigure(encoding="utf-8")

import argparse
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import nibabel as nib
import numpy as np

CORES = {1: "#ff9f43", 4: "#ff6b81", 5: "#5b8cff", 6: "#feca57", 13: "#a29bfe", 2: "#e056fd", 3: "#48dbfb"}


def carregar(p):
    """Em RAS canônico, para os cortes serem axiais em qualquer orientação de origem."""
    return np.asarray(nib.as_closest_canonical(nib.load(str(p))).dataobj)


def main(a):
    ct = nib.as_closest_canonical(nib.load(str(a.tc)))
    hu = np.asarray(ct.dataobj).astype(np.float32)
    m = carregar(a.camaras)
    peri = carregar(a.pericardio) > 0
    prv = carregar(a.prv) > 0
    ref = carregar(a.referencia) > 0 if a.referencia else None
    zs = np.flatnonzero(prv.any(axis=(0, 1)))
    z_ini, z_fim = min(int(zs.max()) + 4, hu.shape[2] - 1), max(int(zs.min()) - 2, 0)
    xs, ys = np.where(peri.any(axis=2))
    x0, x1 = max(xs.min() - 8, 0), min(xs.max() + 8, hu.shape[0])
    y0, y1 = max(ys.min() - 8, 0), min(ys.max() + 8, hu.shape[1])
    cortes = list(range(z_ini, z_fim - 1, -a.passo))
    col = a.colunas
    lin = int(np.ceil(len(cortes) / col))
    fig, eixos = plt.subplots(lin, col, figsize=(col * 3.2, lin * 3.2), facecolor="black")
    for ax in np.ravel(eixos):
        ax.axis("off")
    lo, hi = a.nivel - a.janela / 2, a.nivel + a.janela / 2
    for ax, z in zip(np.ravel(eixos), cortes):
        # GUARDA: em RAS, x cresce para a direita do paciente; transpõe e espelha para a convenção radiológica
        def tela(v):
            return np.flipud(v[x0:x1, y0:y1, z].T)[:, ::-1]
        ax.imshow(np.clip((tela(hu) - lo) / (hi - lo), 0, 1), cmap="gray", interpolation="bilinear")
        ax.contour(tela(peri), levels=[0.5], colors="#f5f6fa", linewidths=0.6, linestyles="dotted")
        for r, c in CORES.items():
            if (m[x0:x1, y0:y1, z] == r).any():
                ax.contour(tela(m == r), levels=[0.5], colors=c, linewidths=0.6)
        if ref is not None and ref[:, :, z].any():
            ax.contour(tela(ref), levels=[0.5], colors="#2ecc71", linewidths=1.0)
        if prv[:, :, z].any():
            ax.contour(tela(prv), levels=[0.5], colors="#ff2d2d", linewidths=1.3)
        ax.set_title(f"z {z}", color="white", fontsize=8, pad=2)
    legenda = "vermelho PRV_DA · pontilhado pericárdio · laranja miocárdio VE · rosa VE · azul VD · roxo AP · amarelo aorta"
    if ref is not None:
        legenda += " · verde referência"
    fig.suptitle(f"{a.titulo}\n{legenda}", color="white", fontsize=9)
    fig.tight_layout(rect=(0, 0, 1, 0.96))
    a.saida.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(a.saida, dpi=a.dpi, facecolor="black")
    print(a.saida)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--tc", type=Path, required=True)
    ap.add_argument("--camaras", type=Path, required=True)
    ap.add_argument("--pericardio", type=Path, required=True)
    ap.add_argument("--prv", type=Path, required=True)
    ap.add_argument("--referencia", type=Path)
    ap.add_argument("--saida", type=Path, required=True)
    ap.add_argument("--titulo", default="PRV_DA, rascunho para revisão médica")
    ap.add_argument("--passo", type=int, default=4)
    ap.add_argument("--colunas", type=int, default=6)
    ap.add_argument("--janela", type=float, default=400)
    ap.add_argument("--nivel", type=float, default=40)
    ap.add_argument("--dpi", type=int, default=100)
    main(ap.parse_args())
