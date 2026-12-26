<img src="assets/icon.svg" width="64" height="64" alt="">

# Near-packaged-optics modulator driver, 106 GBd PAM4

Takes a 0.6 Vppd SerDes signal (main tap, with Tx FFE) after a trace with 15 dB loss at 53 GHz, equalizes and amplifies it, and drives a travelling-wave MZM with 4.0 Vppd between the outer PAM4 levels, from 582 mW.
Process: IHP SG13G2, 130 nm SiGe BiCMOS.

**Status: full-chip layout, LVS match, all mandatory DRC rules clean. Simulated from as-drawn device values with extracted front-end wiring capacitance, a measured channel and a modulator model fitted to a measured device. Not fabricated.** The slow-transistor corners miss the target (see [PVT](#pvt)).

![full layout](docs/layout_full.png)

## Results at 106 GBd PAM4

Typical: 60 °C, nominal supplies, 0.6 Vppd main tap, 0.9 Vppd SerDes peak limit, 55 GHz SerDes bandwidth, 5-tap Tx FFE, 15 dB channel.
Receiver: P802.3dj draft reference, 53 GHz Bessel filter, 15-tap FFE and 1-tap DFE.

| | Typical | 11 PVT cases | Slow-HBT and all-slow |
|---|---|---|---|
| Outer swing (settled 3s to settled 0s), 50 Ω per side | 3.98 Vppd | 3.96 to 4.58 Vppd | 4.12 / 3.81 Vppd |
| Peak-to-peak swing | 4.5 Vppd | 4.3 to 5.1 Vppd | 4.5 / 4.2 Vppd |
| **TDECQ, optical** | **3.1 dB** | 2.9 to 3.8 dB | **4.8 / 5.5 dB** |
| TDECQ, driver alone into 50 Ω | 3.0 dB | 2.7 to 4.1 dB | 4.8 / 5.3 dB |
| Optical extinction ratio, modulator 10° below quadrature | 4.4 dB | 4.2 to 5.0 dB | 4.5 / 4.3 dB |

| Small signal and supply | Typical |
|---|---|
| Gain at DC / 53 GHz, 50 Ω load | 22 / 24 dB |
| Peaking at 53 GHz with the modulator, set by the IBST pin | −4.4 to +3.6 dB (+3.0 dB nominal) |
| S11 to 54 GHz | below −11 dB (−9.8 dB all-slow) |
| S22 to 54 GHz | below −10 dB (−8.8 dB all-fast) |
| Output noise, 50 Ω source included | 19 mVrms |
| Stability factor µ to 200 GHz, differential and common mode | above 1.02 at all 13 PVT corners and at minimum, nominal and maximum boost |
| Power, including terminations | 582 mW, 2.7 pJ/bit (537 mW all-slow, 612 mW all-fast) |

![link at 106 GBd PAM4](docs/link_pam106.png)

**Equalization is shared.** Of the 15 dB, the driver restores about 3 dB, the Tx FFE about 6 dB (typical taps 0.11, −0.38, 1, 0.00, 0.01) and the reference receiver the rest. More peaking in the driver did not lower TDECQ: the output cells run out of current on the peaks. The eye at the driver output is closed before the receiver FFE.

### PVT

Tx taps and boost are re-trained in each case for 4 Vppd. The two slow cases compress. Backing the trained swing off recovers them:

| | 4 Vppd target | 3.2 Vppd target |
|---|---|---|
| Slow HBTs | 4.8 dB | 3.2 dB |
| All slow: HBTs, 100 °C, R +10 %, C +10 %, supplies −5 % | 5.5 dB | 4.1 dB |

### Boost and trace loss

One pin, IBST, sets the tail current of the high-frequency pairs in both CTLE stages. DC gain moves by less than 0.3 dB. At 15 dB loss:

| IBST | 0.1 mA | 0.5 mA | 1 mA | 1.5 mA | 2 mA (nominal) | 2.5 mA | 3 mA |
|---|---|---|---|---|---|---|---|
| Peaking at 53 GHz | −4.4 dB | −0.6 dB | 1.4 dB | 2.4 dB | 3.0 dB | 3.4 dB | 3.6 dB |
| TDECQ, optical | 5.8 dB | 4.6 dB | 3.5 dB | 3.2 dB | 3.1 dB | 3.1 dB | 3.0 dB |

Best of four settings at each loss:

| Loss at 53 GHz | 6 dB | 8 dB | 10 dB | 12 dB | 15 dB | 17 dB | 19 dB |
|---|---|---|---|---|---|---|---|
| IBST | 0.1 mA | 0.1 mA | 1 mA | 1 mA | 2 mA | 3 mA | 3 mA |
| TDECQ, optical | 3.3 dB | 3.6 dB | 4.3 dB | 3.6 dB | 3.1 dB | 3.3 dB | 4.0 dB |

![frequency response](docs/response.png)

## Channel and modulator

![measured inputs](docs/measured_inputs.png)

* **Channel:** measured S-parameters of a Samtec chip-to-chip mezzanine test board ([R. Mellitz et al., IEEE P802.3df](https://www.ieee802.org/3/df/public/tools/c2c/mellitz_3df_02_2207.zip)), 13.9 dB at 53 GHz, plus an ideal 1.1 dB line to reach 15 dB. Its reflections against the driver input are included; crosstalk (below −44 dB) is not.
* **Modulator:** a line model fitted to the measured response of a 2 mm silicon MZM ([arXiv 2611.35453](https://arxiv.org/pdf/2611.35453): 94 GHz at −3 V, VπL 1.5 V·cm). The fit is within 0.45 dB rms and slightly pessimistic, 84 GHz instead of 94.
* **Not measured:** that device has a single-ended series push-pull electrode. A differential driver needs one line per arm, so the dual-drive electrode here is modelled, using the measured junction and loss data.
* **Chosen device:** 1.25 mm long, 36 Ω far-end termination, biased 10° below quadrature. At 1.2 mm a 50 Ω termination costs about 0.9 dB of TDECQ. At 2 mm and 40 Ω, ER rises to 7.9 dB and TDECQ rises by about 0.5 dB. (This scan used a slightly earlier version of the driver.)

## Circuit

![block diagram](docs/schematic_top.png)

Each CTLE stage sums two differential pairs in one load. A resistor-degenerated pair sets the DC gain. A capacitor-coupled pair adds gain only at high frequency, and its tail current is the boost control. The output stage is 8 distributed cascode cells of 12 mA at 227 µm pitch.

* **Tapered lines:** the output line widens from 2.5 to 5.3 µm towards the modulator, and the input line narrows from 2.7 to 2.2 µm. With the back termination raised to 75 Ω, more of the cell current reaches the load at the same power.
* **Damped emitter peaking:** each output cell has 117 fF per side in series with 20 Ω. Without the resistor the cells have negative input resistance and the all-fast corner oscillates near 75 GHz. With it, the all-fast corner stays stable even with 50 % less resistance.

![CTLE stage](docs/schematic_ctle.png)
![pre-driver](docs/schematic_predriver.png)

## Layout

2.6 × 0.6 mm including the seal ring, 1.60 mm². Pads are 80 µm on a 100 µm (RF) or 110 µm (supply) pitch.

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
| VTT, output terminations (on-chip and external) | 4.70 V | 90 mA |
| VCC, CTLE and followers | 2.7 V | 36 mA |
| VT1, pre-driver and output-stage input terminations | 2.05 V | 25 mA |
| VCAS, cascode bases | 2.35 V | 4 mA |
| VBI, input termination | 1.62 V | bias only |
| IREF / IBST, reference currents into the chip | – | 2.5 mA / 0.1 to 3 mA |

Turn VTT on first. In the earlier design, leaving VCAS on without VTT back-drove about 200 mA through the output stage; that structure is unchanged here.

## Other formats

![eyes at four formats](docs/eyes_formats.png)

NRZ uses a 5-tap receiver FFE, PAM4 the reference receiver. Extinction ratio: 4.6 dB (53 GBd NRZ), 2.7 dB (106 GBd NRZ), 5.0 dB (53 GBd PAM4).

## Sensitivity

TDECQ of the driver into 50 Ω, nominal 3.0 dB: front-end wiring capacitance ±30 %, 2.9 to 3.2 dB; follower wiring inductance ×2, 2.9 dB; inductor Q of 8 instead of 14, 3.0 dB; 50 fF of ESD per input pad, 3.3 dB. **Do not raise the SerDes amplitude:** 0.7 Vppd main tap gives 4.5 Vppd outer but 4.5 dB. At 0.5 Vppd it is 3.7 Vppd and 3.1 dB.

## Limits

* **Extraction covers capacitance in the front end only.** Inductances are estimates from line lengths, and the output cells use values extracted from the earlier driver's cell. The new series resistor and larger peaking capacitor in the cell are not in that extraction. Run an EM extraction before tape-out.
* **No ESD protection** is drawn on any pad.
* **SerDes** is a model: 4th-order Bessel at 55 GHz, 0.9 Vppd peak limit (an assumption).
* **TDECQ** is computed on a 433-symbol pattern without driver noise, jitter or crosstalk, not on SSPRQ. Tap training adds about ±0.15 dB of scatter.
* **Input common mode** must be 1.62 V, or the link must be AC-coupled.
* **Output cascode stress:** peak VCE is 3.4 V (typical, worst of the four formats) against a 2.2 to 2.5 V open-base breakdown rating. This relies on the low-impedance base drive; have IHP review it. The low-voltage HBTs that were probed stay below 1.5 V.
* **Bias references** are simulated as ideal current sources. No mismatch, offset or electromigration sign-off has been run.

## Files

`sim/values.json` design targets | `results/drawn.json` as-drawn values | `layout/out/npo_driver_filled.gds` final layout | `layout/out/npo_driver.cdl` LVS netlist | `netlist/npo_driver.cir` SPICE deck | `results/v2/` previous version

```
~/eda/venv/bin/python layout/gen.py                                              # GDS and CDL (needs klayout and the IHP Open PDK)
~/eda/venv/bin/python layout/quick.py npo_driver.gds                             # width, space, grid and density pre-check in seconds
~/eda/venv/bin/python layout/shorts.py npo_driver.gds                            # connectivity check in seconds
layout/fill.sh npo_driver.gds npo_driver_filled.gds no_metal no_topmetal
RUN=_final2 layout/verify.sh npo_driver_filled.gds all                           # DRC and LVS in Docker
python3 layout/drawn.py                                                          # back-annotate drawn values
~/eda/venv/bin/python layout/pex_fe.py; python3 layout/pexsum.py                 # cut for Magic; summarize its extraction
python3 sim/corners.py pvt        # or: loss, boost
python3 sim/eyes.py pam106        # or: nrz53 nrz106 pam53
python3 sim/stab_all.py; python3 sim/stab.py; python3 sim/sens.py; python3 sim/noise.py results/drawn.json
python3 sim/plots.py; python3 docs/schematic.py; ~/eda/venv/bin/python layout/pictures.py
python3 sim/opt.py TAG GENERATIONS SEED; python3 sim/polish2.py OUT.json GENERATIONS SEED IN.json    # re-optimize
```
