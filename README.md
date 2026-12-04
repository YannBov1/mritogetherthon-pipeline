# Team 8 · Placenta diffusion MRI

We designed a diffusion spin-echo EPI acquisition, simulated it on the
TogetherThon placenta phantom, and used navigator echoes to correct a simulated
Nyquist ghost. The Day 3 notebooks evaluate motion correction and diffusion
fitting on the workshop phantom and measured placenta datasets.

## Two-volume phantom pipeline

From the team repository in the TogetherThon environment, run:

```bash
bash run_pipeline.sh
```

The current baseline combines the Day 1 Pulseq exports, packages the saved
nominal flow-only KomaMRI volumes in b = 0, 500 s/mm² order, and reconstructs all
five slices with ramp regridding and partial-Fourier zero filling. The
post-processing stage passes the flow-only images through to the two-point
directional ADC fit. We verified the run in the official TogetherThon image.
The 2D phantom signal is concentrated in the centre slice.

Results go to `outputs/phantom/`. Use `--output-dir PATH` to choose another
location. Outputs include `sequence.seq`, `bvals`, `bvecs`, `raw.mrd`,
`reconstructed_dwi.nii.gz`, `dwi.nii.gz`, `adc.nii.gz`, and `metrics.json`.
The packaged MRD uses repetition indices for volumes and includes the imaging
lines for each slice. The separate navigator demo below uses the original MRDs.

### Baseline ADC check

The fit uses voxels above 5% of peak b = 0 magnitude with positive b = 500
signal. It preserves the **1,247 of 3,101** voxels with negative estimates, where
the reconstructed b = 500 magnitude exceeds b = 0. The phantom reference
provides tissue labels and flow trajectories. In a KomaMRI replay with flow
disabled, zero fitted voxels brightened by more than 5%, compared with 684
with flow enabled. Reconstruction changes the fraction of negative estimates.
The signed map describes two-point apparent attenuation in this flow simulation.

![Centre-slice phantom labels, b500/b0 magnitude ratio and signed two-point ADC map](images/phantom_adc_diagnosis.png)

## Day 1 · Diffusion EPI sequence

We built a Pulseq spin-echo EPI sequence with b = 0 and 500 s/mm², 30% readout
ramp sampling, three navigator echoes per slice and five interleaved slices.
The exported protocol uses TE = 47 ms and TR = 8 s. The figure shows the b = 500
waveforms for the first slice. [Sequence design notebook](day1/pulseq/notebooks/level1_beginner.ipynb)

![Pulseq RF and gradient waveforms for the first slice at b = 500](images/day1_sequence.png)

<details>
<summary>Day 1 MRzero milestone screenshots</summary>

**Milestone 1** · b = 0 with 30% ramp sampling

![MRzero milestone 1 with 30 percent ramp sampling](https://github.com/user-attachments/assets/846786ac-ad1a-4be8-8af0-f42b391b392a)

**Milestone 4** · b = 500 with nominal off-resonance and no gradient delay

![MRzero milestone 4 with nominal off-resonance and no delay](https://github.com/user-attachments/assets/960e555d-b4b5-4e9f-894c-5373fe682ed0)

**Milestone 4** · b = 500 with nominal off-resonance and 3 µs gradient delay

![MRzero milestone 4 with nominal off-resonance and 3 microseconds of delay](https://github.com/user-attachments/assets/04e47a76-7618-47ae-a18c-ceb08adf1e62)

**Milestone 4** · b = 500 with threefold off-resonance and 3 µs gradient delay

![MRzero milestone 4 with threefold off-resonance and 3 microseconds of delay](https://github.com/user-attachments/assets/62b5f1c6-2a1a-415d-9bd5-6a770f952efe)

</details>

### b-value optimisation

The team's b = 0 and 500 pair needs both measurements to estimate ADC and an
unknown baseline signal. In a separate synthetic experiment, TADRED selected
**147, 270, 450 and 500 s/mm²** from the 19 b-values used in the Day 3 IVIM
exercise. Its subset slightly improved on evenly spaced sampling when the
baseline amplitude was known. When we fitted the amplitude, the evenly spaced
subset gave lower held-out ADC RMSE (**0.139 versus 0.214 × 10⁻³ mm²/s**).
[Completed b-value notebook](day1/placenta_b_optimisation.ipynb)

![Candidate b-values and held-out ADC error for full, TADRED, evenly spaced and random protocols](images/day1_bvalue_optimisation.png)

### Bonus · Sequence timing and smaller protocols

The [sequence notebook](day1/pulseq/notebooks/level1_beginner.ipynb)
now measures minimum TE on the hardware raster and checks each candidate with
the workshop validator. The fastest checked readout used 2,000 Hz/pixel and
60% ramp sampling, with **0.680 ms** echo spacing versus **0.760 ms** for the
baseline. At the baseline readout settings, b = 1000 required **51.54 ms** TE.
The candidate sequences need matching raw simulations before pipeline use.
In the synthetic b-value study at SNR 30 with known baseline amplitude,
TADRED's ADC RMSE decreased from **0.131** with two measurements to **0.072**
with eight, in units of 10⁻³ mm²/s. The IVIM objective selected a lower
minimum b-value than the ADC objective.

## Day 2 · Diffusion EPI simulation and reconstruction

This project uses KomaMRI to simulate a diffusion-weighted spin-echo EPI sequence generated with Pulseq on Day 1. We reconstructed the flow-only placenta simulations at two b-values, examined the effect of a simulated readout timing error, and corrected the resulting EPI ghost using navigator echoes.

### KomaMRI simulations and raw data

We simulated the Day 1 Pulseq sequences using the placenta phantom and exported the acquired complex samples in ISMRMRD (`.mrd`) format. The sequence has a 240 × 120 mm in-plane field of view, a 128 × 64 reconstruction matrix, five slices, and three navigator echoes per slice. Each EPI imaging train contains 48 phase-encode lines, so the data have a missing partial-Fourier edge.

The [simulation notebook](day2/simulation/day2_dwi_epi_simulation.ipynb) orders
the sequences as b = 500 followed by b = 0. The saved raw data are in
[`day2/simulation/`](day2/simulation).

| File | Nominal b-value | Phantom motion |
|---|---:|---|
| `raw_1_flowonly.mrd` | 500 s/mm² | Maternal flow only |
| `raw_2_flowonly.mrd` | 0 s/mm² | Maternal flow only |
| `raw_1_fullmotion.mrd` | 500 s/mm² | Flow and additional motion |
| `raw_2_fullmotion.mrd` | 0 s/mm² | Flow and additional motion |

![Raw KomaMRI imaging samples from the central slice at b = 0 and 500, displayed on a shared magnitude scale](images/day2_simulation_raw.png)

The corresponding files in `day2/simulation/delayed/` contain the delayed-sequence simulations. For the flow-only correction experiment, we use `delayed/raw_2_flowonly.mrd` to calibrate on b=0 and apply the calibration to the delayed b=0 and b=500 flow-only data. In the delayed Pulseq files the ADC begins 3 µs earlier relative to the gradients than in the original sequence, creating the intended readout timing mismatch.

To mimic a timing error that is unknown to the reconstruction, we pair the delayed signal with the trajectory from the corresponding **original**, non-delayed raw file. We verified that the paired acquisitions have matching geometry, slice labels, acquisition flags and ordering. The reconstructed corrected and uncorrected images both use the original trajectory. The original non-delayed signal is reconstructed separately as a visual reference.

### Reconstruction and navigator-based correction

#### Linear phase fit from the navigators

For each slice, the sequence includes three unencoded navigator readouts with polarities +, −, +. We use the delayed **b=0 flow-only** navigators to estimate the phase mismatch:

1. Pair the delayed navigator samples with the original k-space trajectory and interpolate both polarities to a common uniform readout grid.
2. Average the two positive-polarity navigators and apply a centered 1D inverse Fourier transform along readout to obtain profiles $N_+(x)$ and $N_-(x)$.
3. Calculate and unwrap their relative phase, $\Delta\phi(x)=\arg[N_+(x)N_-^*(x)]$.
4. Fit $\Delta\phi(x)\approx a(x/\mathrm{FOV}_x)+b$, using signal-dependent weights. We retain the strongest contiguous region where the product of the navigator magnitudes exceeds 10% of its maximum.
5. Apply half the fitted phase with opposite signs to the two imaging-readout polarities. The b=0 fit is also used for the b=500 data.

The navigator fit uses preliminary **linear interpolation on the full readout**, including ramp samples. The imaging-echo interpolation described below uses a Kaiser–Bessel kernel. For slice 2, the fitted slope was approximately 9.810 rad/FOV, with a weighted phase residual RMSE of 0.0129 rad over 80 points.

![Navigator phase difference, linear fit and phase residuals from the central slice](images/day2_navigator_fit.png)

The right-hand panel shows measured phase minus fitted phase. The fit describes the opposing-readout phase difference as a straight line; it is a practical approximation to the timing mismatch, **not a direct estimate of the physical delay in microseconds**. It does not explicitly model the time-varying trajectory displacement on the ramps. The navigators occur before refocusing, so we checked the correction sign against this simulation; it should be validated for other sequences or data.

#### Kaiser–Bessel interpolation

The ADC samples are uniformly spaced in time, but the k-space spacing varies during the readout gradient ramps. We use the original trajectory coordinates to interpolate the complex imaging samples to a uniform Cartesian $k_x$ grid before the Fourier transform.

The reconstruction script uses compact **Kaiser–Bessel radial-basis interpolation**. It solves for coefficients at the irregular sample positions and evaluates the interpolant at Cartesian targets. We normalise it to reproduce a constant signal and avoid extrapolation outside the measured support.

#### Partial Fourier reconstruction with POCS

We assemble the interpolated lines at their measured $k_y$ positions and first form a zero-filled image by a 2D inverse Fourier transform. For partial Fourier, we also use projections onto convex sets (POCS):

1. Estimate the image phase from the symmetric central acquired $k_y$ band of the volume being reconstructed.
2. Project the image onto that phase axis.
3. Transform back to k-space and restore the acquired complex samples, retaining predictions only in missing positions.
4. Repeat for 24 iterations.

The phase estimate is obtained independently for each volume. POCS addresses the missing phase-encode edge; the navigator phase fit addresses the even–odd readout mismatch.

#### Signal attenuation at higher b-value

We reconstructed the two **original, non-delayed flow-only** files, `raw_2_flowonly.mrd` (b=0) and `raw_1_flowonly.mrd` (b=500), with the same interpolation, POCS and display scale. The figure shows both magnitude images, the voxelwise b=500/b=0 magnitude ratio, and the mean signal in an example ROI.

![Nominal flow-only reconstructions at b = 0 and 500, with their magnitude ratio and example ROI](images/day2_signal_attenuation.png)


In the illustrated slice 2 ROI, the b=500 mean magnitude is **0.607 times** the b=0 value, a reduction of about **39%**. This ROI is an example with unverified flow status. The reconstruction script exposes its pixel bounds as `ROI`. Diffusion encoding, flow and reconstruction effects can all contribute to the measured difference.

These plots compare **signal magnitude**, not signal-to-noise ratio (SNR). A quantitative SNR comparison requires an appropriate noise estimate. The ratio map masks positions where b=0 magnitude is below 5% of its maximum to avoid displaying unstable background ratios.

#### Effect of the navigator correction

The middle columns compare the same delayed flow-only signal reconstructed with the original trajectory, before and after applying the b=0 navigator fit. The first column is the original-signal reference; the final column applies POCS to the navigator-corrected data. The half-field-of-view ghost is clearly reduced by the navigator correction in both b-value images.

![Nominal reference and delayed images before and after navigator correction, with a POCS comparison](images/day2_ghost_correction.png)

Changing sampling times can also affect motion-dependent signal, so we use the
nominal reconstruction as a visual reference. The relative magnitude difference
to that reference dropped from **0.857 to 0.027** at b = 0 and from **0.789 to
0.047** at b = 500 after navigator correction. The correction uses the
navigator fit with the nominal trajectory.

Run the [reconstruction and attenuation script](day2/simulation/ReconstructionSimulatedData.py)
with the workshop Python. It defaults to slice 2 and writes figures and NPZ
arrays under `/tmp/simple_delay_recon`. Set `DATA`, `OUT`, `SLICE` and `ROI`
in the script for another comparison.

The [reconstruction bonus exercises](day2/reconstruction/day2_dwi_epi_reconstruction.ipynb)
also compare matched and mismatched echo times, estimate a phase correction
from measured Siemens navigators, and reconstruct KomaMRI's single-slice
off-resonance experiment. Magnitude NRMSE to the zero-off-resonance image
was **0.234** and **0.292** for the 1× and 3× outer-tissue ramps.

![KomaMRI placenta reconstructions at zero, nominal and threefold off-resonance](images/day2_b0_bonus.png)

## Day 3 · Motion correction, denoising and diffusion fitting

### Phantom motion correction

We used phase cross-correlation for the rigid breathing motion and TV-L1
optical flow for local kicks. A threshold on the image residual after rigid
alignment selected **all 9 kick frames and none of the 51 quiet frames**.
On the kick frames, the mean image RMSE against the noise-free reference
dropped from **0.1216 to 0.0306** with selective correction.
[Completed motion-correction notebook](day3/moco-phantom/moco_phantom.ipynb)

![Phantom image RMSE before and after selective correction, with kick windows shaded](images/day3_motion_correction.png)

At SNR 10, fitting the periodic breathing model reduced displacement RMSE
from **0.189 to 0.082 mm**. The tested TV-L1 fields had no nonpositive
Jacobians inside the phantom. On the saved Day 2 centre-slice simulations,
rigid alignment to the same-contrast flow-only reference gave RMSE below
**0.007** at both b-values. A subsequent non-rigid fit gave no further
improvement in that comparison.

### Placenta DWI denoising and IVIM

On the measured 19-b-value slice, total variation reduced the median
neighbour-based noise estimate from **27.3 to 16.0** intensity units. We fitted
IVIM in **all 405 placenta voxels** and compared raw, masked Gaussian and total
variation maps. **D\*** was sensitive to the fit bounds, with **168 of 405**
raw fits close to a limit. The high-b estimate of tissue diffusivity was more
stable in the synthetic noise check.
[Completed denoising and IVIM notebook](day3/ivim-denoise-fit/ivim_denoise_fit.ipynb)

![IVIM perfusion fraction, tissue diffusivity and pseudodiffusivity maps for raw and denoised data](images/day3_ivim_maps.png)

### Joint T2* and ADC fitting on the 0.55 T ZEBRA scan

The verified run direction-averaged **102 volumes into 36 b-value and echo-time
combinations**, then fitted T2* and ADC in **9,771** placenta voxels. It also
explored a two-compartment T2*–IVIM fit on one slice. The two-compartment
model had lower residual-based BIC in **715 of 833** fitted voxels.
Fixing perfusion diffusivity to the mean-signal estimate increased the
between-voxel spread in the fitted perfusion fraction and T2* maps.
[0.55 T fitting notebook](day3/process-055T/process_data.ipynb)

![T2-star and ADC overlays and distributions from the saved ZEBRA scan fit](images/day3_zebra_maps.png)
