<img src="assets/icon.svg" width="64" height="64" alt="">

# Near-packaged-optics modulator driver, 106 GBd PAM4

Takes a SerDes signal of up to 0.6 Vppd (main tap, with Tx FFE) after a trace with 15 dB loss at 53 GHz, equalizes and amplifies it, and drives a travelling-wave MZM. **Optical TDECQ is 1.6 dB typical and at most 2.3 dB over 13 PVT corners, driver noise included, from 590 mW.**
Process: IHP SG13G2, 130 nm SiGe BiCMOS.

**Status: v5, final build. Full-chip layout with ESD protection on every pad, full-wave EM extraction of the RF wiring, LVS match, all mandatory DRC rules clean. Simulated with a measured channel and a modulator model fitted to a measured device. Not fabricated, and the ESD protection is not qualified.** The low TDECQ is bought with a small swing and less optical modulation, see [Trade-off](#trade-off).

![full layout](docs/layout_full.png)

## Results at 106 GBd PAM4

Typical: 60 °C, nominal supplies, IBST 2 mA, main tap up to 0.6 Vppd, 0.9 Vppd SerDes peak limit, 55 GHz SerDes bandwidth, 5-tap Tx FFE, 15 dB channel.
Receiver: P802.3dj draft reference, 53 GHz Bessel filter, 15-tap FFE and 1-tap DFE.

| | Typical, IBST 2 mA | 13 PVT corners, best IBST |
|---|---|---|
| **TDECQ, optical** | **1.5 dB** | **0.9 to 2.2 dB** |
| TDECQ including the driver's own noise | 1.6 dB | 1.1 to 2.3 dB |
| TDECQ, driver alone into 50 Ω | 1.2 dB | 0.6 to 1.9 dB |
| Extinction ratio, modulator 27° below quadrature | 3.65 dB | 3.5 to 3.7 dB (3.5 dB is the minimum used here) |
| Outer OMA, relative to the modulator's peak transmission | −6.7 dB | −6.8 to −6.6 dB |
| OMA − TDECQ, including 2.5 dB of phase-shifter loss | −10.6 dB | −11.4 to −10.1 dB |
| Outer swing at the modulator | 2.2 Vppd | 2.0 to 2.3 Vppd |
| Outer swing / peak-to-peak into 50 Ω per side | 1.9 / 3.3 Vppd | 1.8 to 1.9 / 2.9 to 3.8 Vppd |

| Small signal and supply | |
|---|---|
| Gain at DC / 53 GHz, 50 Ω load | 18 / 29 dB |
| Peaking at 53 GHz with the modulator, set by the IBST pin | 3.0 to 14.3 dB (13.2 dB nominal) |
| S11 to 54 GHz, ESD included | below −10.1 dB (−9.1 dB at R +10 %) |
| S22 to 54 GHz, ESD included | below −7.5 dB (−7.1 dB all-fast) |
| Output noise, 50 Ω source included | 19 mVrms |
| Stability factor µ to 200 GHz, differential and common mode | above 1.17 at all 13 PVT corners and at minimum, nominal and maximum boost |
| Power, including terminations | 590 mW, 2.8 pJ/bit (522 mW all-slow, 620 mW all-fast, 624 mW at +5 % supplies) |

![link at 106 GBd PAM4](docs/link_pam106.png)

**The driver does most of the equalization.** It restores 13 dB of the 15 dB. The Tx FFE (typical taps 0.12, −0.37, 0.45, 0.20, 0.07, relative to 0.6 Vppd) shapes the remainder, so a typical chip needs only 0.27 Vppd on the main tap and the all-slow corner 0.37 Vppd. The eye at the driver output is still closed before the receiver FFE.

### PVT

Tx taps, amplitude and boost are trained in each case; the swing is the smallest that keeps the extinction ratio at 3.5 dB.

| Corner | TDECQ | with driver noise | ER | Main tap | IBST |
|---|---|---|---|---|---|
| Typical | 1.40 dB | 1.52 dB | 3.6 dB | 0.25 Vppd | 3 mA |
| Slow HBTs | 1.75 dB | 1.82 dB | 3.6 dB | 0.37 Vppd | 3 mA |
| Fast HBTs | 1.13 dB | 1.33 dB | 3.6 dB | 0.18 Vppd | 3 mA |
| 0 °C | 1.22 dB | 1.34 dB | 3.6 dB | 0.22 Vppd | 3 mA |
| 100 °C | 1.59 dB | 1.70 dB | 3.6 dB | 0.29 Vppd | 3 mA |
| R +10 % | 1.62 dB | 1.74 dB | 3.7 dB | 0.24 Vppd | 3 mA |
| R −10 % | 1.30 dB | 1.41 dB | 3.6 dB | 0.28 Vppd | 3 mA |
| C +10 % | 1.37 dB | 1.50 dB | 3.5 dB | 0.24 Vppd | 3 mA |
| C −10 % | 1.56 dB | 1.66 dB | 3.7 dB | 0.30 Vppd | 2 mA |
| Supplies −5 % | 1.46 dB | 1.58 dB | 3.6 dB | 0.26 Vppd | 3 mA |
| Supplies +5 % | 1.41 dB | 1.53 dB | 3.6 dB | 0.25 Vppd | 3 mA |
| **All slow:** slow HBTs, 100 °C, R +10 %, C +10 %, supplies −5 % | **2.18 dB** | **2.27 dB** | 3.6 dB | 0.37 Vppd | 3 mA |
| All fast | 0.92 dB | 1.09 dB | 3.6 dB | 0.20 Vppd | 3 mA |

3 mA adds about 13 mW, which takes the typical chip to 603 mW, all-fast to 634 mW and the +5 % supply corner to 638 mW. Staying at 2 mA costs about 0.1 dB of TDECQ on a typical chip.

### Trade-off

The output cells run out of current at large swings, so TDECQ rises with swing. This chip, typical corner, 2 mA:

| Outer swing at the modulator | 2.2 V | 3.0 V | 3.5 V | 4.0 V |
|---|---|---|---|---|
| TDECQ, optical | 1.5 dB | 2.4 dB | 2.9 dB | 4.2 dB |
| Extinction ratio | 3.65 dB | 5.3 dB | 6.4 dB | 7.5 dB |
| Outer OMA, relative to peak transmission | −6.7 dB | −5.2 dB | −4.6 dB | −3.9 dB |

This is not a 4 Vppd driver at 106 GBd PAM4: it reaches 4 V, but at 4.2 dB TDECQ.

### What ESD and extraction cost

| | v4: no ESD, estimated wiring | v5 chip, v4 modulator (1.2 mm, 29°) | **v5: 1.5 mm, 27°** |
|---|---|---|---|
| TDECQ typical / all-slow, before driver noise | 1.45 / 2.24 dB | 1.7 / 2.56 dB | **1.40 / 2.18 dB** |
| Swing at the modulator, typical | 2.7 Vppd | about 2.7 Vppd | 2.2 Vppd |
| S11 / S22, typical | −10.8 / −9.7 dB | | −10.1 / −7.5 dB |
| Chip area | 1.56 mm² | 1.75 mm² | 1.75 mm² |

The ESD diodes and the extracted wiring pushed the all-slow corner over the 2.5 dB target. A 0.3 mm longer modulator needs less swing for the same extinction ratio and brings it back. Its waveguide loss is **not** included in the OMA above: at 16.4 dB/cm it is 2.5 dB, 0.5 dB more than for 1.2 mm, so in OMA − TDECQ the longer device is about 0.2 dB worse. See the next section for a better choice.

### More OMA: a better modulator for the same chip

The v5 settings minimise TDECQ and waste light. With typical TDECQ allowed up to 2.2 dB and corners up to 3.4 dB, the drawn driver chip does much better with another modulator (`sim/omafast.py`, `sim/oma.py`; 3 mA boost, driver noise not included):

| | TDECQ | OMA | Phase-shifter loss | **OMA − TDECQ − loss** |
|---|---|---|---|---|
| v5 modulator, 27° below quadrature | 1.4 dB | −6.7 dB | 2.5 dB | **−10.6 dB** |
| Same device at quadrature, more swing (ER 3.25 dB) | 2.1 dB | −4.6 dB | 2.5 dB | **−9.1 dB** |
| **Lightly doped junction, 3.3 mm, quadrature** | 2.2 dB | −3.5 dB | 0.75 dB | **−6.5 dB** |
| Same, driver re-tuned at equal current (not drawn) | 2.2 dB | −3.4 dB | 0.8 dB | **−6.4 dB** |

Over the 13 corners the lightly doped device gives −7.6 dB (all slow, TDECQ 3.2 dB) to −5.4 dB (all fast), with an extinction ratio of 4.1 dB or more.

* **With driver noise** these points reach 2.5 dB typical and 3.45 dB all slow. Backing the drive off slightly keeps the slow corner in the limit: TDECQ with noise 2.3 / 3.4 dB, and OMA − TDECQ − loss with noise −7.1 dB typical, −8.0 dB all slow (`results/oma_margin.jsonl`). On the same basis the v5 modulator gives −10.7 / −11.5 dB.
* **Junction:** simulated family of the co-designed MZM project (`data/junction_family.json`), body dose × 1.6: VπL 2.0 V·cm, 119 fF/mm, 7.6 Ω·mm, 2.3 dB/cm at 1.35 V reverse bias. The anode needs its own +2.2 V supply. The model is calibrated on one heavily doped device, so this is an extrapolation.
* **Electrode:** 0.67 nH/mm, 90 fF/mm without the junction, 42 Ω termination. A target, not a drawn electrode.
* **The junction loss may be optimistic.** The co-designed project has since dropped the calculated loss used here, because no measurement supports it, and assumes 2.2 times as much doping loss. Re-optimised with that factor (`DK=2.2`), the modulator is 3.2 mm long with a lighter dose (× 1.2, 3.2 dB/cm) and gives −7.6 dB typical, −8.6 dB all slow with driver noise. At a flat 6 dB/cm the same device would lose another 0.9 dB.

#### 70 GHz SerDes instead of 55 GHz

It gains 0.1 to 0.2 dB. The faster SerDes gives back only about 1 dB at Nyquist, and OMA is limited by the driver's output current and speed. OMA − TDECQ − loss, transistor level (`FTX=70e9`):

| | 55 GHz, typ / all slow | 70 GHz, typ / all slow |
|---|---|---|
| Lightly doped modulator | −6.5 / −7.6 dB | −6.4 / −7.5 dB |
| Same, driver re-tuned (not drawn) | −6.4 / −7.4 dB | −6.4 / −7.2 dB |
| Drive backed off, with driver noise | −7.1 / −8.0 dB | −6.9 / −7.9 dB |
| Same, 2.2 × doping loss, modulator re-optimised | −7.6 / −8.6 dB | −7.4 / −8.4 dB |

TDECQ with noise at 70 GHz is 2.2 dB typical and 3.3 dB all slow. The v5 modulator at its own bias goes from 1.40 to 1.34 dB typical and stays at 2.2 dB all slow. The specifications above keep the 55 GHz SerDes.

### Boost and trace loss

One pin, IBST, sets the tail current of the high-frequency pairs in both CTLE stages. DC gain moves by less than 0.5 dB. At 15 dB loss:

| IBST | 0.1 mA | 0.5 mA | 1 mA | 1.5 mA | 2 mA (nominal) | 2.5 mA | 3 mA |
|---|---|---|---|---|---|---|---|
| Peaking at 53 GHz | 3.0 dB | 8.1 dB | 10.9 dB | 12.3 dB | 13.2 dB | 13.9 dB | 14.3 dB |
| TDECQ, optical | 2.8 dB | 1.9 dB | 1.8 dB | 1.6 dB | 1.5 dB | 1.45 dB | 1.4 dB |

Best of four settings at each loss:

| Loss at 53 GHz | 6 dB | 8 dB | 10 dB | 12 dB | 15 dB | 17 dB | 19 dB |
|---|---|---|---|---|---|---|---|
| IBST | 1 mA | 3 mA | 2 mA | 3 mA | 3 mA | 3 mA | 3 mA |
| TDECQ, optical | 1.5 dB | 1.5 dB | 1.4 dB | 1.3 dB | 1.4 dB | 1.5 dB | 1.6 dB |

![frequency response](docs/response.png)

## Channel and modulator

![measured inputs](docs/measured_inputs.png)

* **Channel:** measured S-parameters of a Samtec chip-to-chip mezzanine test board ([R. Mellitz et al., IEEE P802.3df](https://www.ieee802.org/3/df/public/tools/c2c/mellitz_3df_02_2207.zip)), 13.9 dB at 53 GHz, plus an ideal 1.1 dB line to reach 15 dB. Its reflections against the driver input are included; crosstalk (below −44 dB) is not.
* **Modulator:** a line model fitted to the measured response of a 2 mm silicon MZM ([arXiv 2611.35453](https://arxiv.org/pdf/2611.35453): 94 GHz at −3 V, VπL 1.5 V·cm). The fit is within 0.45 dB rms and slightly pessimistic, 84 GHz instead of 94.
* **Not measured:** that device has a single-ended series push-pull electrode. A differential driver needs one line per arm, so the dual-drive electrode here is modelled, using the measured junction and loss data.
* **Chosen device:** 1.5 mm long, 31 Ω far-end termination, biased 27° below quadrature. The low bias point raises the extinction ratio at a small swing, at the cost of OMA. A 10 % longer device gives 1.4 dB of TDECQ, 5° more or less offset 1.4 / 1.6 dB, with the swing re-trained each time.

## Circuit

![block diagram](docs/schematic_top.png)

Each CTLE stage sums two differential pairs in one load. A resistor-degenerated pair sets the DC gain. A capacitor-coupled pair adds gain only at high frequency, and its tail current is the boost control. The output stage is 8 distributed cascode cells of 13 mA at 217 µm pitch.

* **Tapered lines:** the output line widens from 2.5 to 5.0 µm towards the modulator, and the input line narrows from 5.9 to 2.1 µm. The back termination is 51 Ω.
* **Degenerated output cells:** 39 Ω of emitter resistance linearizes each cell. 32 fF per side in series with 17 Ω adds gain at high frequency. The resistor keeps the input resistance of the cell positive; the all-fast corner stays stable with 30 % less resistance and 30 % more capacitance.

![CTLE stage](docs/schematic_ctle.png)
![pre-driver](docs/schematic_predriver.png)

## Layout

2.89 × 0.61 mm including the seal ring, 1.75 mm². Pads are 80 µm on a 100 µm (RF) or 110 µm (supply) pitch.

![front-end layout](docs/layout_frontend.png)
![front-end devices](docs/layout_frontend_core.png)
![output cell](docs/layout_cell.png)

| Check | Result |
|---|---|
| LVS, filled layout | Netlists match, 387 devices |
| DRC, filled layout | Clean on all mandatory rules. Only recommended pad rules (names ending in R) are flagged |
| Density | Every layer above the PDK minimum. TopMetal2 is the closest, at 27.5 % against 25 % |

## ESD protection

![ESD schematic](docs/schematic_esd.png)

* **Supplies and VBI:** each pad has an RC-triggered clamp, a 1840 µm high-voltage NMOS. VTT uses two in series, because 4.5 V exceeds the rating of one.
* **RF pads:** one PDK 2 kV diode to the supply and one to ground, spread along a narrow feed line. The line inductance absorbs most of the diode capacitance; the pair costs 0.1 dB of TDECQ.
* **IREF and IBST:** a diode pair each, to VCAS and VCC.

![ESD at the input pad](docs/layout_esd.png)
![supply clamp](docs/layout_clamp.png)

Simulated peak pad voltage against ground for a human-body-model pulse (`sim/esd.py`):

| Pin | +0.5 kV | +1 kV | +2 kV | −0.5 kV | −1 kV | −2 kV |
|---|---|---|---|---|---|---|
| VCC, VT1, VCAS, VBI | 2.9 V | 4.1 V | 5.7 V | −2.1 V | −3.2 V | −5.4 V |
| VTT | 6.5 V | 8.9 V | 11.9 V | −2.1 V | −3.2 V | −5.5 V |
| INP, INN, IREF, IBST | 6.4 V | 10.2 V | 13.7 V | −2.8 V | −4.6 V | −8.1 V |
| OUTP, OUTN | 9.9 V | 12.7 V | 15.3 V | −2.8 V | −4.6 V | −8.1 V |

**Read this as roughly 500 V class on the RF and bias pins, not 2 kV.** The collector-base breakdown of the HBTs is 4.8 V (npn13G2) and 8.5 V (npn13G2V), so the output pads exceed it even at 0.5 kV for a few nanoseconds. The models have no snapback and no thermal failure, and charged-device (CDM) pulses were not simulated. Handle the die as ESD-sensitive and have IHP review the structures.

The clamps leak 12 nA at 100 °C and VTT draws 24 µA through its bleeders. Ramp supplies in 10 µs or longer: a 1 µs ramp triggers a clamp, which then draws up to 33 mA.

## EM extraction

The RF metal was cut from the final layout and solved with openEMS from 5 to 70 GHz: input and output feeds with their ESD taps, front-end wiring, one output cell, and straight pieces of both lines. The results were fitted to L/C networks, which every simulation above uses.

![EM fit](docs/em_fit.png)

*Dots: full wave. Lines: the network used in simulation.*

| Structure | rms / maximum S error of the fit | Finding |
|---|---|---|
| Input feed | 0.001 / 0.003 | 207 pH, 34 fF at the pad |
| Output feed | 0.001 / 0.002 | 123 pH, 34 fF at the pad |
| Front-end wiring | 0.001 / 0.002 | CTLE loads 44.6 pH each (estimate was 43); follower wires 14.5 and 4.3 pH (estimate was 13) |
| Output cell | 0.003 / 0.009 | Base riser 14.9 pH, collector riser 27.2 pH, 1.5 fF between them |
| Straight lines | below 0.001 / 0.003 | C 1 to 3 % above and L 3 to 5 % below the 2-D line model, now corrected |

The full-wave runs use lossless metal and the differential mode. Conductor loss comes from the 2-D skin-effect model, device-level wiring capacitance from Magic.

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

NRZ uses a 5-tap receiver FFE, PAM4 the reference receiver. Swing and taps are those of a settled level 15 % above 106 GBd PAM4. Extinction ratio: 4.55 dB (53 GBd NRZ), 4.0 dB (106 GBd NRZ), 4.0 dB (53 GBd PAM4). The 106 GBd PAM4 eye is a separate run from the tables and reads 0.1 dB lower.

## Sensitivity

Optical TDECQ with the link re-trained, nominal 1.51 dB at IBST 2 mA:

| Change | TDECQ |
|---|---|
| All extracted inductances +10 / −10 % | 1.44 / 1.56 dB |
| Front-end wiring capacitance +30 / −30 % | 1.58 / 1.46 dB |
| ESD wiring capacitance +50 % | 1.56 dB |
| No ESD on the RF pads | 1.40 dB |
| Peaking inductors +15 % | 1.46 dB |
| Inductor Q of 8 instead of 14 | 1.51 dB |
| Supply rails with package inductance | 1.51 dB |

**Tunable terminations** were considered and left out (`sim/term.py`). Lowering the three on-chip 50 Ω terminations (input, output back, output-stage input) by 9 % gains 0.1 dB, but by the same amount on a typical chip (1.40 to 1.32 dB) as in the all-slow corner (2.17 to 2.07 dB). A fixed 46 Ω would do the same without switches; it is not in this layout.

## Limits

* **ESD is simulated, not qualified**, and the RF pins are realistically 500 V class at best; see [ESD protection](#esd-protection).
* **OMA** in the results table excludes phase-shifter loss (2.5 dB) unless stated; coupling and passive losses are never included.
* **EM extraction** covers one output cell, reused for all eight, and the differential mode only. Common-mode behaviour uses the same elements. Supply and ground wiring is not extracted.
* **SerDes** is a model: 4th-order Bessel at 55 GHz, 0.9 Vppd peak limit (an assumption).
* **TDECQ** is computed on a 1500-symbol pattern, not on SSPRQ, without jitter or crosstalk. Driver noise is added afterwards by calculation (`sim/noise_tdecq.py`); it costs 0.07 to 0.20 dB, and brings the all-slow corner to 2.3 dB.
* **Link training** is ideal: taps, amplitude and boost are optimized for each chip and corner.
* **Input common mode** must be 1.62 V, or the link must be AC-coupled.
* **Output cascode stress:** peak VCE is 2.9 V (typical, worst of the four formats) against a 2.2 to 2.5 V open-base breakdown rating. This relies on the low-impedance base drive; have IHP review it. The low-voltage HBTs that were probed stay below 1.5 V.
* **Bias references** are simulated as ideal current sources. No mismatch, offset or electromigration sign-off has been run.

## Files

`sim/values.json` design targets | `results/drawn.json` as-drawn values | `layout/out/npo_driver_filled.gds` final layout | `layout/out/npo_driver.cdl` LVS netlist | `netlist/npo_driver.cir` SPICE deck | `em/extracted.json` EM results | `results/v5_final/` this version, archived | `results/v4_final/` without ESD and EM extraction | `results/v3_final/` 4 V swing

```
~/eda/venv/bin/python layout/gen.py                                              # GDS and CDL (needs klayout and the IHP Open PDK)
~/eda/venv/bin/python layout/quick.py npo_driver.gds                             # width, space, grid and density pre-check in seconds
~/eda/venv/bin/python layout/shorts.py npo_driver.gds                            # connectivity check in seconds
layout/fill.sh npo_driver.gds npo_driver_filled.gds no_metal no_topmetal
RUN=_new layout/verify.sh npo_driver_filled.gds all                              # DRC and LVS in Docker; NATIVE=1 here and for fill.sh uses the local KLayout
~/eda/venv/bin/python layout/pex_fe.py; python3 layout/pexsum.py                 # cut for Magic; summarize its extraction
~/eda/venv/bin/python layout/pex_esd.py                                          # the same for the ESD diode wiring
for a in "fi -692 0 -233 145 INP" "fo 1735 0 2071 145 OUTP" "fe -304 0 -18 125 INP,y1p,y2p,z1p,z2p,dp" "cell 868 0 1085 100 dp,OUTP"; do ~/eda/venv/bin/python em/cut.py $a; done
python3 em/lines.py                                                              # EM geometries: cut from layout/out/raw.gds, and straight lines
em/run_all.sh; python3 em/lcm.py plot                                            # full-wave runs in Docker (em/docker), then the L/C fit
python3 layout/drawn.py                                                          # back-annotate drawn, EM and ESD values
python3 sim/esd.py                                                               # HBM pulses, clamp leakage, supply ramp
sim/run_all.sh                    # PVT, boost, swing, loss, eyes, sensitivity: over an hour on a shared 12-core machine, can be restarted
python3 sim/stab_all.py; python3 sim/stab.py; python3 sim/noise.py results/drawn.json; python3 sim/noise_tdecq.py
python3 sim/plots.py; python3 docs/schematic.py; ~/eda/venv/bin/python layout/pictures.py
python3 sim/omafast.py mod; python3 sim/oma.py results/omafast_mod.json light all 2.2,3.0          # best OMA - TDECQ modulator for this chip
FTX=70e9 SFX=_70 python3 sim/omafast.py mod          # same with a 70 GHz SerDes; DK=2.2 for the higher doping loss
python3 sim/opt4.py               # re-optimize (options at the top of the file)
```
