"""Compara duas máscaras na mesma grade: Dice, cobertura, distância de superfície e extremos craniocaudais.

Serve para medir um rascunho contra uma referência, ou o rascunho contra a versão revisada (quanto a revisão
mudou). As máscaras precisam ter a mesma forma e a mesma matriz afim.

Uso: python comparar_mascaras.py --a rascunho.nii.gz --b referencia.nii.gz [--rotulo caso01] [--saida resultado.json]
"""
import sys

sys.stdout.reconfigure(encoding="utf-8")

import argparse
import json
from pathlib import Path

import nibabel as nib
import numpy as np
from scipy import ndimage as ndi


def superficie(m):
    return m & ~ndi.binary_erosion(m, ndi.generate_binary_structure(3, 1))


def comparar(a, b, sp):
    """a, b: máscaras booleanas na mesma grade RAS; sp: espaçamento em mm. z cresce para cima (cranial)."""
    va, vb = float(a.sum()), float(b.sum())
    inter = float((a & b).sum())
    ml = float(np.prod(sp)) / 1000
    r = dict(volume_a_ml=round(va * ml, 2), volume_b_ml=round(vb * ml, 2),
             dice=round(2 * inter / (va + vb), 3) if va + vb else None,
             b_coberto_por_a=round(inter / vb, 3) if vb else None, a_dentro_de_b=round(inter / va, 3) if va else None)
    if not (va and vb):
        return r
    caixa = tuple(slice(max(int(i.min()) - 2, 0), int(i.max()) + 3) for i in np.nonzero(a | b))
    a, b = a[caixa], b[caixa]
    sa, sb = superficie(a), superficie(b)
    da = ndi.distance_transform_edt(~sb, sampling=sp)[sa]
    db = ndi.distance_transform_edt(~sa, sampling=sp)[sb]
    todas = np.r_[da, db]
    r.update(distancia_superficie_media_mm=round(float(todas.mean()), 2),
             hd95_mm=round(float(np.percentile(todas, 95)), 1))
    za, zb = np.flatnonzero(a.any(axis=(0, 1))), np.flatnonzero(b.any(axis=(0, 1)))
    r.update(topo_a_menos_b_mm=round(float((za[-1] - zb[-1]) * sp[2]), 1),
             fim_b_menos_a_mm=round(float((zb[0] - za[0]) * sp[2]), 1))
    comuns = sorted(set(za) & set(zb))
    d = []
    for z in comuns:
        ca = np.array(ndi.center_of_mass(a[:, :, z])) * sp[:2]
        cb = np.array(ndi.center_of_mass(b[:, :, z])) * sp[:2]
        d.append(float(np.linalg.norm(ca - cb)))
    r.update(cortes_em_comum=len(comuns), distancia_centros_mediana_mm=round(float(np.median(d)), 1) if d else None)
    return r


def main(x):
    ia, ib = nib.load(str(x.a)), nib.load(str(x.b))
    if ia.shape != ib.shape or not np.allclose(ia.affine, ib.affine, atol=1e-3):
        raise SystemExit("As máscaras não estão na mesma grade.")
    ia, ib = nib.as_closest_canonical(ia), nib.as_closest_canonical(ib)  # GUARDA: extremos craniocaudais pedem eixo 2 = S
    sp = np.asarray(ia.header.get_zooms()[:3], float)
    r = dict(rotulo=x.rotulo or x.a.parent.name, a=x.a.name, b=x.b.name,
             **comparar(np.asarray(ia.dataobj) > 0, np.asarray(ib.dataobj) > 0, sp))
    if x.saida:
        x.saida.parent.mkdir(parents=True, exist_ok=True)
        x.saida.write_text(json.dumps(r, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(r, ensure_ascii=False))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--a", type=Path, required=True, help="máscara avaliada (o rascunho)")
    ap.add_argument("--b", type=Path, required=True, help="máscara de comparação (referência ou revisão)")
    ap.add_argument("--rotulo")
    ap.add_argument("--saida", type=Path)
    main(ap.parse_args())
