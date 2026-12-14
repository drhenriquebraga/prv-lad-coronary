# Radioterapia.AI — PRV LAD Coronary

Part of the Radioterapia.AI Local Suite. PRV LAD Coronary is an add-on to MOOSE that creates a draft planning risk volume around the left anterior descending artery on adult radiotherapy CT, including non-contrast CT. The PRV rules use no trained weights.

`License: Apache-2.0` · `Version: 1.0.0` · `Python 3.9+` · `CPU only` · `No trained weights` · `Adults`

> **Support tool. Not validated for clinical use.**
> This is not a medical device. It does not diagnose and does not replace
> professional judgement. It has no ANVISA registration, no CE mark and no FDA
> clearance. Every mask it writes is a **draft** that a physician must review
> and correct in the treatment planning system before any clinical use. It was
> designed for **adult** cardiac anatomy only. See [NOTICE](NOTICE).

It is built to run inside the Radioterapia.AI Local Suite, and it also runs on
its own, on any computer with Python.

## What it does

<p align="center">
  <img src="img/banner.png" alt="PRV LAD Coronary — planning risk volume of the LAD on radiotherapy CT. Python, Apache-2.0, non-contrast CT, no trained weights, adults" width="100%">
</p>

The left anterior descending artery (LAD) is the coronary vessel most exposed
in left-sided breast radiotherapy and in many thoracic plans, and the dose it
receives is linked to later coronary events. Planning systems need it as an
organ at risk. Most planning CTs, however, are acquired **without contrast**,
where the LAD cannot be traced voxel by voxel, and the heart beats and moves
with breathing during treatment.

So this add-on does not try to find the lumen. It draws the **planning risk
volume (PRV)** of the LAD: the approximate region of the vessel plus a margin,
built along an estimated anatomical path. Its full extent requires physician review. It
starts from what open models already segment well — the cardiac chambers from
[MOOSE](https://github.com/ENHANCE-PET/MOOSE) and the pericardium from
[TotalSegmentator](https://github.com/wasserth/TotalSegmentator) — and places
the LAD by anatomy: in the fat of the anterior interventricular groove, between
the two ventricles.

<p align="center">
  <img src="img/exemplo.png" alt="Three axial slices and an anterior view of a non-contrast planning CT, with the LAD PRV in violet over the cardiac chambers and the pericardium" width="100%">
</p>

## Inputs and method

MOOSE supplies the cardiac chamber masks, and TotalSegmentator supplies the
pericardial mask. These upstream segmentations use pretrained models. The PRV
stage applies explicit anatomical rules and has no neural network or trained
weights of its own.

The output is a draft planning risk volume, rather than a segmentation of the
vessel lumen. Review the entire course on the source CT, including both ends.
The rules can produce a connected mask without covering the full artery; the
proximal segment may need to be extended manually.

The source code for this add-on is Apache-2.0. Its dependencies retain their
own licences and citation requirements; consult their projects and NOTICE.

## How it draws the PRV

1. **Chambers first.** MOOSE `clin_ct_cardiac` gives the myocardium, the four
   chambers, the aorta and the pulmonary artery.
2. **Pericardium.** The `trunk_cavities` task of TotalSegmentator gives the
   pericardial sac. `pericardio_ts.py` joins it with the heart and the left
   atrial appendage, and removes lungs, airway, oesophagus, bones, liver,
   stomach, spleen and the descending aorta.
3. **The groove.** On each axial slice, the code finds the anterior junction of
   the interventricular septum (left ventricular myocardium touching the right
   ventricle) and the point of epicardial fat just in front of it.
4. **A curved path, not a straight line.** Consecutive points are joined by a
   minimum-cost path that cannot cross the chambers, the myocardium or the
   great vessels, and cannot leave the pericardium. Above the groove the path
   starts in the fat between the pulmonary trunk and the left atrial appendage;
   below the right ventricle it follows the left ventricular surface to the
   apex.
5. **Image evidence where there is some.** Where the CT shows the vessel, the
   path is pulled towards it.
6. **The PRV.** A tube of 2.0 / 1.5 / 1.0 mm radius (proximal, middle and
   distal thirds) plus a margin of **2 mm on the horizontal segment**, before
   the artery enters the groove, and **3 mm on the descending segment**, with a
   5 mm ramp between them. The PRV keeps at most **one voxel** of the chambers,
   myocardium and great vessels, stays inside the pericardium, has no empty
   axial slice and is one connected component.

## What is ours, and what is not

**The segmentations it starts from are not ours.** MOOSE (ENHANCE-PET) segments
the chambers, and TotalSegmentator (Wasserthal et al.) segments the pericardium
and the neighbouring organs. Neither is included here: install them from their
own repositories and cite them. Neither project reviewed or endorsed this
add-on.

This repository holds only the rule-based code that turns those masks into the
LAD PRV, plus two tools to review it. The method was designed by Dr. Henrique
Braga, radiation oncologist.

## Requirements

- Python 3.9 or newer and the packages in `requirements.txt`.
- [MOOSE](https://github.com/ENHANCE-PET/MOOSE) with the `clin_ct_cardiac` model.
- [TotalSegmentator](https://github.com/wasserth/TotalSegmentator), tasks
  `total` and `trunk_cavities`. `pericardio_ts.py` switches off its usage
  statistics before the first prediction.
- A CPU can run the PRV rules; the two segmentation models take a
  few minutes per CT on CPU.

## Usage

All masks must be on the CT grid. Any orientation is accepted: the code works
in RAS internally and writes the PRV back on the grid of the original CT.

```
# 1. cardiac chambers (MOOSE, clin_ct_cardiac): a label map on the CT grid
# 2. organs (TotalSegmentator, task total): one file per structure
TotalSegmentator -i ct.nii.gz -o segmentations

# 3. corrected pericardium
python pericardio_ts.py --tc ct.nii.gz --segmentacoes segmentations --saida output

# 4. LAD PRV
python da_sulco.py --tc ct.nii.gz --camaras moose_clin_ct_cardiac.nii.gz \
    --pericardio output/pericardio_corrigido.nii.gz \
    --apendice segmentations/atrial_appendage_left.nii.gz --saida output

# 5. review sheet
python mosaico_prv.py --tc ct.nii.gz --camaras moose_clin_ct_cardiac.nii.gz \
    --pericardio output/pericardio_corrigido.nii.gz \
    --prv output/PRV_DA_rascunho.nii.gz --saida output/review.png
```

The MOOSE label map is expected with its `clin_ct_cardiac` numbering:
1 myocardium, 2 left atrium, 3 right atrium, 4 left ventricle, 5 right
ventricle, 6 aorta, 13 pulmonary artery.

Program messages and option names are in Brazilian Portuguese: `tc` is the CT,
`camaras` the chambers, `pericardio` the pericardium, `apendice` the left atrial
appendage, `saida` the output folder, and `DA` (descendente anterior) is the
LAD.

## Outputs

| File | Content |
|---|---|
| `PRV_DA_rascunho.nii.gz` | The LAD PRV, a binary mask on the CT grid |
| `ficha_prv.json` | Method, parameters, volume, length, slices, SHA-256 of every input, and the draft status |
| `linha_central.json` | The centreline, in voxel indices and in world coordinates (mm) |
| `pericardio_corrigido.nii.gz` | The corrected pericardium used as envelope |

Margins and radii are command-line options (`--margem-mm`,
`--margem-horizontal-mm`, `--raio-proximal`, `--raio-medio`, `--raio-distal`,
`--borda-camaras-voxels`).

`comparar_mascaras.py` measures a draft against another mask on the same grid
(Dice, coverage, surface distance, HD95, cranio-caudal ends), for example the
draft against the version a physician corrected.

## Limitations

- **Not validated.** It was developed on public adult CTs of the
  TotalSegmentator dataset and checked visually. There is no clinical
  validation.
- **Adults only.** Paediatric hearts were not considered.
- **Without contrast, the distal third is an anatomical estimate.** Where the
  CT shows nothing, the path follows the anatomy alone and can be several
  millimetres away from the true vessel near the ends.
- **It inherits the errors of the masks it uses.** If MOOSE misses the right
  ventricle (effusion, cardiomegaly, surgery, pacemaker artefact), the groove
  is misplaced without warning.
- **Normal anatomy only.** Anomalous coronary origin, a LAD that wraps around
  the apex, and dextrocardia are not modelled.
- The proximal segment can be missing when the path from the pulmonary trunk to
  the groove is too tortuous; the physician extends it.

## Reporting a problem

Open an issue with the versions of this add-on, MOOSE and TotalSegmentator, the
CT voxel spacing and orientation, and what you expected. **Never attach patient
data**: no CT, no DICOM, no RTSTRUCT, no screenshot with a name, an ID or a
date. If a problem only shows on a real case, describe it in words or reproduce
it on a public dataset.

## Security

Found something that could expose patient data? **Do not open a public issue.**
Use GitHub's private vulnerability reporting on this repository, described in
[SECURITY.md](SECURITY.md).

## How to cite

[CITATION.cff](CITATION.cff) carries the machine-readable citation; GitHub
renders a "Cite this repository" button from it. Cite MOOSE and
TotalSegmentator as their authors ask.

## Licence and name

The source code is released under the **[Apache License 2.0](LICENSE)**.

- **[NOTICE](NOTICE)** must accompany every redistribution (section 4(d) of the
  licence). It carries the third-party credits and the declaration that this is
  not validated for clinical use.
- **The name is not licensed.** "Radioterapia.AI" may not be used to identify
  derived products; see [TRADEMARK.md](TRADEMARK.md).

Copyright © 2026 Henrique Faria Braga. Radioterapia.AI is a trade name and a
website, not a legal entity.

Learn more at **[radioterapia.ai](https://radioterapia.ai)**.
