# TOPAS Scoring Overview (source-based)

This note summarizes what scorers exist in the stock TOPAS source, how their
outputs are written, and how to interpret the data. All references are to the
source files in `/home/xhh2c/Applications/TOPAS/OpenTOPAS`.

## 1) Built-in scorer quantities

The built-in quantity names registered by TOPAS are listed in
`TsScoringHub::TsScoringHub`:

- ambientdoseequivalent
- dosetomedium
- dosetowater
- dosetomaterial
- energydeposit
- protonlet
- protonlet_denominator
- charge
- effectivecharge
- kineticenergyatsurface
- fluence
- energyfluence
- origincount
- stepcount
- pet
- surfacecurrent
- surfacetrackcount
- opticalphotoncount
- phasespace

Source: [Applications/TOPAS/OpenTOPAS/scoring/TsScoringHub.cc](../../Applications/TOPAS/OpenTOPAS/scoring/TsScoringHub.cc#L56-L76)

The mapping from quantity name to scorer class is in
`TsScoringHub::InstantiateScorer` (same file). For example:
- `dosetomedium` -> `TsScoreDoseToMedium`
- `dosetowater` / `dosetomaterial` -> `TsScoreDoseToMaterial`

Source: [Applications/TOPAS/OpenTOPAS/scoring/TsScoringHub.cc](../../Applications/TOPAS/OpenTOPAS/scoring/TsScoringHub.cc#L96-L133)

## 2) Scorer type: binned vs ntuple

### Binned scorers (voxel/bin outputs)
Most built-in scorers inherit `TsVBinnedScorer` and write voxel/bin grids.
These include the quantities above **except**:
- phasespace
- opticalphotoncount

You can confirm the two exceptions are **ntuple scorers** by their class
inheritance:

- `TsScorePhaseSpace : public TsVNtupleScorer`
  [Applications/TOPAS/OpenTOPAS/scoring/TsScorePhaseSpace.hh](../../Applications/TOPAS/OpenTOPAS/scoring/TsScorePhaseSpace.hh#L34-L38)

- `TsScoreOpticalPhotonCount : public TsVNtupleScorer`
  [Applications/TOPAS/OpenTOPAS/scoring/TsScoreOpticalPhotonCount.hh](../../Applications/TOPAS/OpenTOPAS/scoring/TsScoreOpticalPhotonCount.hh#L34-L38)

### Ntuple scorers (row-based outputs)
Ntuple scorers use `TsVNtupleScorer`, which creates an ntuple file and writes
rows (one row per hit/entry).

Source: [Applications/TOPAS/OpenTOPAS/scoring/TsVNtupleScorer.cc](../../Applications/TOPAS/OpenTOPAS/scoring/TsVNtupleScorer.cc#L37-L58)

## 3) Output formats and file extensions

### 3.1 Binned scorers (TsVBinnedScorer)
Binned scorers support these `OutputType` values:
- CSV
- Binary
- Root
- XML
- Dicom

Source: [Applications/TOPAS/OpenTOPAS/scoring/TsVBinnedScorer.cc](../../Applications/TOPAS/OpenTOPAS/scoring/TsVBinnedScorer.cc#L726-L737)

File extensions:
- CSV -> `.csv`
- Binary -> `.binheader` + `.bin`
- Dicom -> `.dcm`

Source: [Applications/TOPAS/OpenTOPAS/scoring/TsVBinnedScorer.cc](../../Applications/TOPAS/OpenTOPAS/scoring/TsVBinnedScorer.cc#L748-L768)

### 3.2 Ntuple scorers (TsVNtupleScorer)
Ntuple outputs support:
- ASCII
- Binary
- ROOT

PhaseSpace additionally supports:
- Limited

Source: [Applications/TOPAS/OpenTOPAS/scoring/TsVNtupleScorer.cc](../../Applications/TOPAS/OpenTOPAS/scoring/TsVNtupleScorer.cc#L52-L58)

## 4) CSV header and row order for binned scorers

### 4.1 Header content
The CSV header includes:
- TOPAS version, parameter file, scorer name
- component or surface
- bin headers (X/Y/Z) when applicable
- quantity name + unit
- report values (Sum/Mean/Count/etc)

Source: [Applications/TOPAS/OpenTOPAS/scoring/TsVBinnedScorer.cc](../../Applications/TOPAS/OpenTOPAS/scoring/TsVBinnedScorer.cc#L2510-L2585)

### 4.2 Row order (indexing)
Rows are written in nested loops with **Z slowest, Y middle, X fastest**:

- loop order: `k` (Z) -> `j` (Y) -> `i` (X)
- for non-energy-binned data, the row prints `i, j, k, value`

Source: [Applications/TOPAS/OpenTOPAS/scoring/TsVBinnedScorer.cc](../../Applications/TOPAS/OpenTOPAS/scoring/TsVBinnedScorer.cc#L2644-L2661)

The internal 1D index is:

```
idx = i * fNj * fNk + j * fNk + k
```

Source: [Applications/TOPAS/OpenTOPAS/scoring/TsVBinnedScorer.cc](../../Applications/TOPAS/OpenTOPAS/scoring/TsVBinnedScorer.cc#L2651-L2652)

If energy or time binning is enabled, extra columns are appended for underflow,
energy/time bins, and overflow (plus an additional bin for "no incident" when
binning by incident energy).

Source: [Applications/TOPAS/OpenTOPAS/scoring/TsVBinnedScorer.cc](../../Applications/TOPAS/OpenTOPAS/scoring/TsVBinnedScorer.cc#L2663-L2685)

## 5) How to interpret the values

### 5.1 Example: DoseToMedium
Dose is computed as:

```
Dose = edep / (density * voxel_volume) * weight * OutputWeightingFactor
```

Source: [Applications/TOPAS/OpenTOPAS/scoring/TsScoreDoseToMedium.cc](../../Applications/TOPAS/OpenTOPAS/scoring/TsScoreDoseToMedium.cc#L65-L82)

The value is accumulated into the voxel/bin with `AccumulateHit`.

### 5.2 Example: EnergyDeposit
Energy deposit is accumulated as weighted edep:

```
edep *= weight
AccumulateHit(aStep, edep)
```

Source: [Applications/TOPAS/OpenTOPAS/scoring/TsScoreEnergyDeposit.cc](../../Applications/TOPAS/OpenTOPAS/scoring/TsScoreEnergyDeposit.cc#L44-L56)

### 5.3 Report values (Sum/Mean/Count/etc)
The column names you see after the quantity in the header correspond to report
values such as `Sum`, `Mean`, `Count_in_Bin`, `Variance`, etc.

Source: [Applications/TOPAS/OpenTOPAS/scoring/TsVBinnedScorer.cc](../../Applications/TOPAS/OpenTOPAS/scoring/TsVBinnedScorer.cc#L2573-L2585)

## 6) Ntuple schemas

### 6.1 PhaseSpace scorer
`OutputType=Limited` columns:
- Particle Type (sign from z direction)
- Energy (-ve if new history)
- Position X, Y, Z
- Direction Cosine X, Y
- Weight

`OutputType` not Limited (full):
- Position X, Y, Z
- Direction Cosine X, Y
- Energy
- Weight
- Particle Type (PDG)
- CosZIsNegative flag
- IsNewHistory flag
- Optional: TOPAS time, time of flight, run/event/track/parent IDs, charge,
  creator process, vertex info, random seeds

Source: [Applications/TOPAS/OpenTOPAS/scoring/TsScorePhaseSpace.cc](../../Applications/TOPAS/OpenTOPAS/scoring/TsScorePhaseSpace.cc#L98-L173)

### 6.2 OpticalPhotonCount scorer
Columns:
- Local position X, Y, Z
- Wavelength
- Arrival time
- ProcessID (1 Scintillation, 2 Cerenkov, 3 Absorption)

Source: [Applications/TOPAS/OpenTOPAS/scoring/TsScoreOpticalPhotonCount.cc](../../Applications/TOPAS/OpenTOPAS/scoring/TsScoreOpticalPhotonCount.cc#L49-L54)

## 7) Practical interpretation tips

- For binned scorers, the output is **per voxel/bin**, and the report column
  names indicate how the values are aggregated.
- For ntuple scorers, each row is a **single scored event** (e.g., a particle
  crossing a surface for phase space).
- The **direction or coordinate system** of your PHSP source can flip the
  apparent depth trend. Always validate the beam direction (e.g., sign of
  direction cosines) before assuming a Z-axis inversion.

If you want, I can add a section for any specific scorer (e.g., Fluence,
LET, SurfaceCurrent) by reading its `ProcessHits` function.
