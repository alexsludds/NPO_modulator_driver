<img src="assets/icon.svg" width="64" height="64" alt="">

# Near-packaged-optics modulator driver, 106 GBd PAM4

Takes a SerDes signal of up to 0.6 Vppd (main tap, with Tx FFE) after a trace with 15 dB loss at 53 GHz, equalizes and amplifies it, and drives a travelling-wave MZM. **Optical TDECQ is 1.5 dB typical and at most 2.3 dB over PVT, from 590 mW.**
Process: IHP SG13G2, 130 nm SiGe BiCMOS.

**Status: full-chip layout, LVS match, all mandatory DRC rules clean. Simulated from as-drawn device values with extracted front-end wiring capacitance, a measured channel and a modulator model fitted to a measured device. Not fabricated.** The low TDECQ is bought with a smaller swing and less optical modulation, see [Trade-off](#trade-off).

![full layout](docs/layout_full.png)

## Results at 106 GBd PAM4

Typical: 60 °C, nominal supplies, IBST 2 mA, main tap up to 0.6 Vppd, 0.9 Vppd SerDes peak limit, 55 GHz SerDes bandwidth, 5-tap Tx FFE, 15 dB channel.
Receiver: P802.3dj draft reference, 53 GHz Bessel filter, 15-tap FFE and 1-tap DFE.

| | Typical | 13 PVT corners |
|---|---|---|
| **TDECQ, optical** | **1.5 dB** | **1.0 to 2.2 dB** |
| TDECQ including the driver's own noise | 1.6 dB | 1.1 to 2.3 dB |
| TDECQ, driver alone into 50 Ω | 1.6 dB | 1.0 to 2.3 dB |
| Extinction ratio, modulator 29° below quadrature | 3.6 dB | 3.5 to 3.7 dB (3.5 dB is the minimum used here) |
| Outer OMA, relative to the modulator's peak transmission | −7.0 dB | −7.0 to −6.8 dB |
| Outer swing at the modulator | 2.7 Vppd | 2.55 to 2.9 Vppd |
| Outer swing / peak-to-peak into 50 Ω per side | 2.3 / 3.7 Vppd | 2.2 to 2.4 / 3.2 to 4.0 Vppd |

| Small signal and supply | |
|---|---|
| Gain at DC / 53 GHz, 50 Ω load | 19 / 30 dB |
| Peaking at 53 GHz with the modulator, set by the IBST pin | 2.9 to 14.0 dB (13.0 dB nominal) |
| S11 to 54 GHz | below −10.8 dB (−9.2 dB all-slow) |
| S22 to 54 GHz | below −9.7 dB (−8.1 dB all-fast) |
| Output noise, 50 Ω source included | 22 mVrms |
| Stability factor µ to 200 GHz, differential and common mode | above 1.02 at all 13 PVT corners and at minimum, nominal and maximum boost |
| Power, including terminations | 590 mW, 2.8 pJ/bit (522 mW all-slow, 620 mW all-fast, 624 mW at +5 % supplies) |

![link at 106 GBd PAM4](docs/link_pam106.png)

**The driver does most of the equalization.** It restores 13 dB of the 15 dB. The Tx FFE (typical taps 0.12, −0.33, 0.44, 0.20, 0.11, relative to 0.6 Vppd) shapes the remainder, so a typical chip needs only 0.27 Vppd on the main tap and the all-slow corner 0.39 Vppd. The eye at the driver output is still closed before the receiver FFE.

### PVT

Tx taps, amplitude and boost are trained in each case; the swing is the smallest that keeps the extinction ratio at 3.5 dB.

| Corner | TDECQ | ER | Main tap | IBST |
|---|---|---|---|---|
| Typical | 1.45 dB | 3.6 dB | 0.26 Vppd | 3 mA |
| Slow / fast HBTs | 1.8 / 1.1 dB | 3.6 / 3.5 dB | 0.38 / 0.19 Vppd | 3 mA |
| 0 / 100 °C | 1.3 / 1.7 dB | 3.6 / 3.6 dB | 0.22 / 0.31 Vppd | 3 mA |
| R +10 / −10 % | 1.7 / 1.4 dB | 3.7 / 3.6 dB | 0.24 / 0.28 Vppd | 3 mA |
| C +10 / −10 % | 1.5 / 1.5 dB | 3.6 / 3.6 dB | 0.26 / 0.28 Vppd | 2 / 3 mA |
| Supplies −5 / +5 % | 1.5 / 1.45 dB | 3.6 / 3.6 dB | 0.27 / 0.25 Vppd | 3 mA |
| **All slow:** slow HBTs, 100 °C, R +10 %, C +10 %, supplies −5 % | **2.24 dB** | 3.55 dB | 0.39 Vppd | 3 mA |
| All fast | 1.0 dB | 3.6 dB | 0.21 Vppd | 3 mA |

3 mA adds about 13 mW, which takes the typical chip to 603 mW and the +5 % supply corner to 638 mW. Staying at 2 mA costs about 0.1 dB of TDECQ.

### Trade-off

The output cells run out of current at large swings, so TDECQ rises with swing. This chip, typical corner, 2 mA:

| Outer swing at the modulator | 2.7 V | 3.0 V | 3.5 V | 4.0 V |
|---|---|---|---|---|
| TDECQ, optical | 1.5 dB | 1.8 dB | 2.3 dB | 3.0 dB |
| Extinction ratio | 3.6 dB | 4.1 dB | 4.9 dB | 5.8 dB |
| Outer OMA, relative to peak transmission | −7.0 dB | −6.5 dB | −5.7 dB | −5.1 dB |

The previous version (4 V, 1.25 mm, 10° below quadrature; `results/v3_final/`) had 3 dB more OMA. Net of TDECQ, the new typical chip needs about 0.8 dB more laser power than that one for the same receiver margin.

**Correction to earlier numbers.** The previous README quoted 3.1 dB typical and 5.5 dB all-slow for that version. Those runs used a 433-symbol pattern and started from a held symbol, which added a slow thermal-like drift. Measured the same way as here (from the average level, 1000 symbols) it has 3.7 dB typical and 6.7 dB all-slow.

### Boost and trace loss

One pin, IBST, sets the tail current of the high-frequency pairs in both CTLE stages. DC gain moves by less than 0.5 dB. At 15 dB loss:

| IBST | 0.1 mA | 0.5 mA | 1 mA | 1.5 mA | 2 mA (nominal) | 2.5 mA | 3 mA |
|---|---|---|---|---|---|---|---|
| Peaking at 53 GHz | 2.9 dB | 8.0 dB | 10.7 dB | 12.1 dB | 13.0 dB | 13.6 dB | 14.0 dB |
| TDECQ, optical | 2.9 dB | 2.1 dB | 1.8 dB | 1.6 dB | 1.5 dB | 1.5 dB | 1.4 dB |

Best of four settings at each loss:

| Loss at 53 GHz | 6 dB | 8 dB | 10 dB | 12 dB | 15 dB | 17 dB | 19 dB |
|---|---|---|---|---|---|---|---|
| IBST | 1 mA | 2 mA | 3 mA | 3 mA | 3 mA | 3 mA | 3 mA |
| TDECQ, optical | 1.6 dB | 1.5 dB | 1.3 dB | 1.4 dB | 1.5 dB | 1.6 dB | 1.7 dB |

![frequency response](docs/response.png)

## Channel and modulator

![measured inputs](docs/measured_inputs.png)

* **Channel:** measured S-parameters of a Samtec chip-to-chip mezzanine test board ([R. Mellitz et al., IEEE P802.3df](https://www.ieee802.org/3/df/public/tools/c2c/mellitz_3df_02_2207.zip)), 13.9 dB at 53 GHz, plus an ideal 1.1 dB line to reach 15 dB. Its reflections against the driver input are included; crosstalk (below −44 dB) is not.
* **Modulator:** a line model fitted to the measured response of a 2 mm silicon MZM ([arXiv 2611.35453](https://arxiv.org/pdf/2611.35453): 94 GHz at −3 V, VπL 1.5 V·cm). The fit is within 0.45 dB rms and slightly pessimistic, 84 GHz instead of 94.
* **Not measured:** that device has a single-ended series push-pull electrode. A differential driver needs one line per arm, so the dual-drive electrode here is modelled, using the measured junction and loss data.
* **Chosen device:** 1.2 mm long, 31 Ω far-end termination, biased 29° below quadrature. The low bias point raises the extinction ratio at a small swing, at the cost of OMA. A 10 % longer device gives 1.4 dB of TDECQ, 5° more or less offset 1.4 / 1.7 dB, with the swing re-trained each time.

## Circuit

![block diagram](docs/schematic_top.png)

Each CTLE stage sums two differential pairs in one load. A resistor-degenerated pair sets the DC gain. A capacitor-coupled pair adds gain only at high frequency, and its tail current is the boost control. The output stage is 8 distributed cascode cells of 13 mA at 217 µm pitch.

* **Tapered lines:** the output line widens from 2.5 to 5.0 µm towards the modulator, and the input line narrows from 5.9 to 2.1 µm. The back termination is 51 Ω.
* **Degenerated output cells:** 39 Ω of emitter resistance linearizes each cell. 32 fF per side in series with 17 Ω adds gain at high frequency. The resistor keeps the input resistance of the cell positive; the all-fast corner stays stable with 30 % less resistance and 30 % more capacitance.

![CTLE stage](docs/schematic_ctle.png)
![pre-driver](docs/schematic_predriver.png)

## Layout

2.6 × 0.6 mm including the seal ring, 1.56 mm². Pads are 80 µm on a 100 µm (RF) or 110 µm (supply) pitch.

![front-end layout](docs/layout_frontend.png)
![front-end devices](docs/layout_frontend_core.png)
![output cell](docs/layout_cell.png)

| Check | Result |
|---|---|
| LVS, filled layout | Netlists match, 298 devices |
| DRC, filled layout | Clean on all mandatory rules. Only recommended pad rules (names ending in R) are flagged |
| Density | Every layer above the PDK minimum. TopMetal2 is the closest, at 27.3 % against 25 % |

## Supplies

| Rail | Voltage | Current |
|---|---|---|
| VTT, output terminations (on-chip and external) | 4.50 V | 94 mA |
| VCC, CTLE and followers | 2.7 V | 40 mA |
| VT1, pre-driver and output-stage input terminations | 2.00 V | 24 mA |
| VCAS, cascode bases | 2.35 V | 4 mA |
| VBI, input termination | 1.62 V | bias only |
| IREF / IBST, reference currents into the chip | – | 2.5 mA / 0.1 to 3 mA |

Turn VTT on first. In the driver this output stage comes from, leaving VCAS on without VTT back-drove about 200 mA through the output stage; that structure is unchanged here.

## Other formats

![eyes at four formats](docs/eyes_formats.png)

NRZ uses a 5-tap receiver FFE, PAM4 the reference receiver. Swing and taps are those of a settled level 15 % above 106 GBd PAM4. Extinction ratio: 4.8 dB (53 GBd NRZ), 4.2 dB (106 GBd NRZ), 3.9 dB (53 GBd PAM4).

## Sensitivity

Optical TDECQ with the link re-trained, nominal 1.54 dB at IBST 2 mA: front-end wiring capacitance ±30 %, 1.5 to 1.6 dB; follower wiring inductance ×2, 1.5 dB; inductor Q of 8 instead of 14, 1.5 dB; peaking inductors +15 %, 1.5 dB; 50 fF of ESD per input pad, 1.6 dB.

## Limits

* **Extraction covers capacitance in the front end only.** Inductances are estimates from line lengths, and the output cells use values extracted from the earlier driver's cell. The new series resistor and larger peaking capacitor in the cell are not in that extraction. Run an EM extraction before tape-out.
* **No ESD protection** is drawn on any pad.
* **SerDes** is a model: 4th-order Bessel at 55 GHz, 0.9 Vppd peak limit (an assumption).
* **TDECQ** is computed on a 1500-symbol pattern, not on SSPRQ, without jitter or crosstalk. Driver noise is added afterwards by calculation (`sim/noise_tdecq.py`); it costs 0.06 to 0.15 dB, and brings the all-slow corner to 2.3 dB.
* **Link training** is ideal: taps, amplitude and boost are optimized for each chip and corner.
* **Input common mode** must be 1.62 V, or the link must be AC-coupled.
* **Output cascode stress:** peak VCE is 3.1 V (typical, worst of the four formats) against a 2.2 to 2.5 V open-base breakdown rating. This relies on the low-impedance base drive; have IHP review it. The low-voltage HBTs that were probed stay below 1.5 V.
* **Bias references** are simulated as ideal current sources. No mismatch, offset or electromigration sign-off has been run.

## Files

`sim/values.json` design targets | `results/drawn.json` as-drawn values | `layout/out/npo_driver_filled.gds` final layout | `layout/out/npo_driver.cdl` LVS netlist | `netlist/npo_driver.cir` SPICE deck | `results/v4_final/` this version, archived | `results/v3_final/` previous version (4 V swing)

```
~/eda/venv/bin/python layout/gen.py                                              # GDS and CDL (needs klayout and the IHP Open PDK)
~/eda/venv/bin/python layout/quick.py npo_driver.gds                             # width, space, grid and density pre-check in seconds
~/eda/venv/bin/python layout/shorts.py npo_driver.gds                            # connectivity check in seconds
layout/fill.sh npo_driver.gds npo_driver_filled.gds no_metal no_topmetal
RUN=_new layout/verify.sh npo_driver_filled.gds all                              # DRC and LVS in Docker; NATIVE=1 here and for fill.sh uses the local KLayout
python3 layout/drawn.py                                                          # back-annotate drawn values
~/eda/venv/bin/python layout/pex_fe.py; python3 layout/pexsum.py                 # cut for Magic; summarize its extraction
sim/run_all.sh                    # PVT, boost, swing, loss, eyes, sensitivity: about 30 min, can be restarted
python3 sim/stab_all.py; python3 sim/stab.py; python3 sim/noise.py results/drawn.json; python3 sim/noise_tdecq.py
python3 sim/plots.py; python3 docs/schematic.py; ~/eda/venv/bin/python layout/pictures.py
python3 sim/opt4.py               # re-optimize (options at the top of the file)
```
