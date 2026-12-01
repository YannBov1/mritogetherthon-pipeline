# DAY 1 TEAM 8: Diffusion EPI sequence

Today we implemented the Diffusion EPI sequence using pulseq.
Simulation
Milestone 1: b=0, ramp_sampling = 30%
<img width="2000" height="500" alt="image" src="https://github.com/user-attachments/assets/846786ac-ad1a-4be8-8af0-f42b391b392a" />
 
Milestone 4 with b=500:
 
GRADIENT_DELAY = 0.0          # in SECONDS: e.g. 3e-6 = a 3 us gradient delay
B0_SCALE = 1.0                # off-resonance of the phantom: 0 = none, 1 = realistic, 3 = strong -> distortions
 <img width="2000" height="500" alt="image" src="https://github.com/user-attachments/assets/960e555d-b4b5-4e9f-894c-5373fe682ed0" />


 
GRADIENT_DELAY = 3e-6
B0_SCALE = 1.0                # off-resonance of the phantom: 0 = none, 1 = realistic, 3 = strong -> distortions
  <img width="2000" height="500" alt="image" src="https://github.com/user-attachments/assets/04e47a76-7618-47ae-a18c-ceb08adf1e62" />

GRADIENT_DELAY = 3e-6
B0_SCALE = 3.0                # off-resonance of the phantom: 0 = none, 1 = realistic, 3 = strong -> distortions
 
 <img width="2000" height="500" alt="image" src="https://github.com/user-attachments/assets/62b5f1c6-2a1a-415d-9bd5-6a770f952efe" />


# DAY 2 TEAM 8: Diffusion EPI simulation and reconstruction

This project uses KomaMRI to simulate a diffusion-weighted spin-echo EPI sequence generated with Pulseq on Day 1. We reconstructed the flow-only placenta simulations at two b-values, examined the effect of a simulated readout timing error, and corrected the resulting EPI ghost using navigator echoes.

## 1. KomaMRI simulations and raw data

We simulated the Day 1 Pulseq sequences using the placenta phantom and exported the acquired complex samples in ISMRMRD (`.mrd`) format. The sequence has a 240 × 120 mm in-plane field of view, a 128 × 64 reconstruction matrix, five slices, and three navigator echoes per slice. Each EPI imaging train contains 48 phase-encode lines, so the data have a missing partial-Fourier edge.

The simulation notebook orders the sequences as b=500 followed by b=0. The raw files in `team/day2/simulation/` are:

| File | Nominal b-value | Phantom motion |
|---|---:|---|
| `raw_1_flowonly.mrd` | 500 s/mm² | Maternal flow only |
| `raw_2_flowonly.mrd` | 0 s/mm² | Maternal flow only |
| `raw_1_fullmotion.mrd` | 500 s/mm² | Flow and additional motion |
| `raw_2_fullmotion.mrd` | 0 s/mm² | Flow and additional motion |

The corresponding files in `team/day2/simulation/delayed/` contain the delayed-sequence simulations. For the flow-only correction experiment, we use `delayed/raw_2_flowonly.mrd` to calibrate on b=0 and apply the calibration to the delayed b=0 and b=500 flow-only data. In the delayed Pulseq files the ADC begins 3 µs earlier relative to the gradients than in the original sequence, creating the intended readout timing mismatch.

To mimic a timing error that is unknown to the reconstruction, we pair the delayed signal with the trajectory from the corresponding **original**, non-delayed raw file. We verified that the paired acquisitions have matching geometry, slice labels, acquisition flags and ordering. The reconstructed corrected and uncorrected images both use the original trajectory. The original non-delayed signal is reconstructed separately as a visual reference.

## 2. Reconstruction and navigator-based correction

### Linear phase fit from the navigators

For each slice, the sequence includes three unencoded navigator readouts with polarities +, −, +. We use the delayed **b=0 flow-only** navigators to estimate the phase mismatch:

1. Pair the delayed navigator samples with the original k-space trajectory and interpolate both polarities to a common uniform readout grid.
2. Average the two positive-polarity navigators and apply a centered 1D inverse Fourier transform along readout to obtain profiles $N_+(x)$ and $N_-(x)$.
3. Calculate and unwrap their relative phase, $\Delta\phi(x)=\arg[N_+(x)N_-^*(x)]$.
4. Fit $\Delta\phi(x)\approx a(x/\mathrm{FOV}_x)+b$, using signal-dependent weights. We retain the strongest contiguous region where the product of the navigator magnitudes exceeds 10% of its maximum.
5. Apply half the fitted phase with opposite signs to the two imaging-readout polarities. The b=0 fit is also used for the b=500 data.

The navigator fit uses preliminary **linear interpolation on the full readout**, including ramp samples. The imaging-echo interpolation described below uses a Kaiser–Bessel kernel. For slice 2, the fitted slope was approximately 9.810 rad/FOV, with a weighted phase residual RMSE of 0.0129 rad over 80 points.

<img width="1760" height="560" alt="image" src="https://github.com/user-attachments/assets/16878dea-fdcc-4a45-9d45-dc65e7a84844" />

The right-hand panel shows measured phase minus fitted phase. The fit describes the opposing-readout phase difference as a straight line; it is a practical approximation to the timing mismatch, **not a direct estimate of the physical delay in microseconds**. It does not explicitly model the time-varying trajectory displacement on the ramps. The navigators occur before refocusing, so we checked the correction sign against this simulation; it should be validated for other sequences or data.

### Kaiser–Bessel interpolation

The ADC samples are uniformly spaced in time, but the k-space spacing varies during the readout gradient ramps. We use the original trajectory coordinates to interpolate the complex imaging samples to a uniform Cartesian $k_x$ grid before the Fourier transform.

The notebook implements a compact **Kaiser–Bessel radial-basis interpolator**: it solves for coefficients at the irregular sample positions and evaluates the interpolant at Cartesian targets. We normalize it to reproduce a constant signal and avoid extrapolation outside the measured support. This is a direct interpolation approach, not a full Kaiser–Bessel NUFFT or an implementation of MONALISA.

### Partial Fourier reconstruction with POCS

We assemble the interpolated lines at their measured $k_y$ positions and first form a zero-filled image by a 2D inverse Fourier transform. For partial Fourier, we also use projections onto convex sets (POCS):

1. Estimate the image phase from the symmetric central acquired $k_y$ band of the volume being reconstructed.
2. Project the image onto that phase axis.
3. Transform back to k-space and restore the acquired complex samples, retaining predictions only in missing positions.
4. Repeat for 24 iterations.

The phase estimate is obtained independently for each volume. POCS addresses the missing phase-encode edge; the navigator phase fit addresses the even–odd readout mismatch.

## 3. Signal attenuation at higher b-value

We reconstructed the two **original, non-delayed flow-only** files, `raw_2_flowonly.mrd` (b=0) and `raw_1_flowonly.mrd` (b=500), with the same interpolation, POCS and display scale. The figure shows both magnitude images, the voxelwise b=500/b=0 magnitude ratio, and the mean signal in an example ROI.

<img width="2560" height="640" alt="image" src="https://github.com/user-attachments/assets/ddab810c-00fa-4d67-96bc-84cf83adeefc" />


In the illustrated slice 2 ROI, the b=500 mean magnitude is **0.607 times** the b=0 value, a reduction of about **39%**. The ROI is an example and has not been verified against a high-flow or IVS map. The notebook exposes its pixel bounds as `ROI`; use the phantom or flow map to choose a known high-flow region before attributing the reduction specifically to maternal flow. Diffusion encoding, flow and reconstruction effects can all contribute to the measured difference.

These plots compare **signal magnitude**, not signal-to-noise ratio (SNR). A quantitative SNR comparison requires an appropriate noise estimate. The ratio map masks positions where b=0 magnitude is below 5% of its maximum to avoid displaying unstable background ratios.

## 4. Effect of the navigator correction

The middle columns compare the same delayed flow-only signal reconstructed with the original trajectory, before and after applying the b=0 navigator fit. The first column is the original-signal reference; the final column applies POCS to the navigator-corrected data. The half-field-of-view ghost is clearly reduced by the navigator correction in both b-value images.

<img width="2400" height="960" alt="image" src="https://github.com/user-attachments/assets/bf3115b3-510d-416a-a88f-03fbc9c83d34" />

The reference is useful for visual comparison but is not exact ground truth for the delayed signal: changing sampling times can also affect motion-dependent signal. The correction shown here uses the navigator fit, not the delayed sequence's stored trajectory.

## Files and reproducibility

- [Reconstruction and attenuation notebook](navigator_reconstruction_and_diffusion.ipynb) — run the cells in order in the workshop Docker Python environment. The first cell defines `DATA` and `OUT`; set them to your local input and writable output folders as needed.
- [Navigator fit data and plot](slice2_navigator_only_fit.png).
- [Navigator-only reconstruction arrays](slice2_navigator_only_recon.npz) — complex images and k-space, POCS images and sampling masks.
- [Flow-only attenuation arrays and ROI measurement](slice2_flow_signal_attenuation.npz).

The notebook defaults to slice 2. Set `SLICE` for another slice and update the ROI to a meaningful region in that slice. The notebook initially writes results under `/tmp/simple_delay_recon` inside the container; change `OUT` to a mounted directory if you want them to persist outside the container.
