# Team 8 · Placenta diffusion MRI

We designed a diffusion spin-echo EPI acquisition, simulated it on the
TogetherThon placenta phantom, and used navigator echoes to correct a simulated
Nyquist ghost. The Day 3 notebooks evaluate motion correction and diffusion
fitting on the workshop phantom and measured placenta datasets.

## Two-volume phantom pipeline

From the team repository in the TogetherThon environment, run:

```bash
bash run_pipeline.sh --mode replay
```

The current baseline combines the Day 1 Pulseq exports, packages the saved
nominal flow-only KomaMRI volumes in b = 0, 500 s/mm² order, and reconstructs all
five slices with ramp regridding and partial-Fourier zero filling. The
post-processing stage passes the flow-only images through to the two-point
directional ADC fit. We verified the run in the official TogetherThon image.
The 2D phantom signal is concentrated in the centre slice.

Results go to `outputs/phantom/`. Use `--mode replay --output-dir PATH` to choose another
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

### Bonus · Sequence extensions and protocol optimisation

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

#### Fat-suppression preparations

We repeated the KomaMRI raw-data simulation using **no preparation, CHESS, SPIR, SPAIR and STIR**. The existing IVS and outer phantom spins have zero off-resonance, so for a controlled fat-suppression test we added a synthetic layer up to 4 mm outside their projected boundary. This is an illustrative geometric layer, not an anatomical maternal-fat segmentation. The original phantom and the boundary-fat phantom were each simulated with all five methods, producing ten raw datasets.

![Original phantom outline and synthetic fat layer](day2/simulation/fat_suppression_study/phantom_interface_geometry.png)

The experiment uses 1.5 T, a single slice, b=0, TE = 47 ms and TR = 8 s. The SPIR, SPAIR and STIR inversion time is 243 ms (inversion center to imaging-excitation center), chosen for the synthetic fat T1 of 350 ms. Fat has a single −220.33 Hz resonance and 32 samples through the slice; motion and noise are absent and B0/B1 are spatially uniform. These assumptions make this a **demonstration**, not a clinical comparison.

![Simulated EPI magnitude images for all fat-suppression methods](day2/simulation/fat_suppression_study/all_methods_reconstruction.png)

All image panels use the same display window. The added boundary signal is displaced by EPI chemical shift, so it does not appear at exactly the physical boundary. Images were reconstructed with the same Kaiser–Bessel radial-basis interpolation and 24 POCS iterations.

To measure the added fat, we subtract the original-phantom **complex zero-filled image** from the boundary-fat image for each method, before POCS and magnitude calculation. The table gives its L2 norm relative to the no-preparation result. The final column is the original phantom's complex-image norm relative to no preparation. Neither column is SNR or an ROI mean.

| Preparation | Pulse / expected selectivity | Fat signal ratio | Original-phantom signal ratio |
|---|---|---:|---:|
| None | No fat preparation | 1.000 | 1.000 |
| CHESS | Fat-frequency Gaussian 90° saturation and spoiler | 0.064 | 0.999 |
| SPIR | Fat-frequency Gaussian inversion, spoiler and TI | 0.020 | 0.996 |
| SPAIR | Fat-frequency adiabatic inversion with a frequency sweep, spoiler and TI | 0.085 | 0.991 |
| STIR | Slice-selective broadband inversion of fat **and water**, spoiler and TI | 0.142 | 0.722 |

These numbers are specific to the selected pulses, TI, T1 values and noiseless phantom; they do **not** establish a clinical ranking. STIR reduces the original phantom signal as well as fat because its inversion is not chemically selective.

![Isolated added-fat component across methods](day2/simulation/fat_suppression_study/all_methods_fat_component.png)

##### RF pulse shapes and spectral response

![Actual exported preparation RF waveforms](day2/simulation/fat_suppression_study/fat_methods_rf_profiles.png)

The top row shows each exported RF waveform's real baseband component and amplitude envelope. The bottom row shows its carrier offset, or the SPAIR adiabatic frequency sweep. The STIR pulse also has a slice-select gradient, which is not shown in this RF-only figure.

![Simulated pre-excitation frequency response](day2/simulation/fat_suppression_study/fat_methods_spectral_response.png)

The curves show idealized longitudinal magnetization immediately before imaging excitation, as a function of spin frequency at the slice center. Orange and blue curves use T1 = 350 and 1510 ms **at every frequency**; the dotted vertical lines mark nominal fat and water. STIR's curve is position dependent because its inversion is slice selective. These curves do not test B0/B1 heterogeneity, a multi-peak fat spectrum, or multislice steady state.

**RF limitation:** the simulated STIR inversion pulse peaks at approximately 15.6 µT, above the 10 µT B1 value listed in KomaMRI's default `Scanner()` hardware limits. The simulation and Pulseq timing check do not establish scanner feasibility. RF peak/SAR, gradients/PNS, preparation profiles and multislice interactions need scanner-specific validation.

The [study folder](day2/simulation/fat_suppression_study/) contains all ten ISMRMRD raw files, exact `.seq` files, complex reconstructions, plots, metrics, and scripts; its [README](day2/simulation/fat_suppression_study/README.md) explains how to reproduce the experiment. It does not modify the original phantom files.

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

#### Kaiser–Bessel versus full-sinc interpolation

The Day 2 reconstruction and both automated pipeline modes support `kaiser` (the default) and `sinc`. Kaiser–Bessel uses a compact radial-basis kernel. The full-sinc option fits a dense nonuniform sinc kernel using all readout samples and a truncated-SVD pseudoinverse (`rcond=1e-6`) to control the ill-conditioning caused by nonuniform sampling. Both interpolate the complex signal, normalise the response to a constant and set values outside the acquired support to zero. This is a finite-data regularised sinc-kernel interpolation, not an ideal infinite-data reconstruction or a NUFFT; the cutoff can affect the result.

The comparison reconstructs the **same original flow-only** raw files at b = 0 and 500 s/mm², slice 2, with 24 POCS iterations and no navigator phase correction. Each row uses a common display scale based on the Kaiser–Bessel image. The third column is the absolute magnitude difference on that same scale.

![Kaiser–Bessel and full-sinc reconstructions and their absolute difference](pipeline/figures/15_interpolation_comparison.png)

The magnitude difference relative to the Kaiser–Bessel image's L2 norm is **6.97% at b = 0** and **5.53% at b = 500**. These values measure the difference between the reconstructions; without a reference they do not establish which is more accurate. The sinc result depends on the pseudoinverse cutoff and the finite set of measured samples.

For the Day 2 script, set `REGRID_METHOD=sinc` (or `kaiser`) before running `day2/simulation/ReconstructionSimulatedData.py`; the navigator fit still uses its preliminary linear interpolation. To reproduce the figure and its JSON metrics, run:

```bash
python day2/simulation/compare_interpolation.py --output /tmp/interpolation-comparison
```

For the automated pipelines, select the method with `--interpolation`:

```bash
bash run_pipeline.sh --mode simulate --interpolation sinc --output /tmp/sinc-simulation
bash run_pipeline.sh --mode replay --interpolation sinc --output-dir /tmp/sinc-replay
```

Simulation mode uses POCS; replay mode retains its zero-filled reconstruction. The selected method is recorded in the simulated `images.npz` or replay `metrics.json`.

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


# Automated end-to-end research demonstration

`run_pipeline.sh` runs unattended in the TogetherThon environment. Its default path connects the team's b-value optimisation, Pulseq sequence compiler, KomaMRI simulation, Kaiser–Bessel/POCS reconstruction, single-echo ADC modelling and an exploratory signal mask/QC report. The figures below were generated by a complete default run on the organiser's flow phantom; they are representative results, not screenshots from the separate human-scan notebooks.

**Scope:** This is a single-slice, single-echo *demonstration*, not a complete replacement for the Day 3/4 multi-echo human-placenta analysis. The simulated Bloch model here does not include Brownian diffusion. The resulting fitted apparent ADC may reflect flow, phase and reconstruction effects. The Day 4 output here is a connected **signal mask**, not an anatomically validated placenta segmentation, and the simple volume QC checks only for nonfinite or zero images. The human-scan T2*/ADC model, DTIPlayground QC, reference-free multi-echo segmentation and their stability checks are not yet integrated into this simulated-data path. The default simulation has no fat tissue, and no hardware-delay correction is applied; changing the fat preparation affects the sequence but does not reproduce the separate fat-interface study. Do not use the output for clinical decisions or claim full DTI/placenta validation.

## Run and options

From the team folder in the workshop image:

```bash
bash run_pipeline.sh
bash run_pipeline.sh --output /tmp/placenta_demo --fat chess --directions six --te-ms 60
bash run_pipeline.sh --candidates /path/to/my_protocol.bval --keep 3 --snr 30 --motion flow
bash run_pipeline.sh --help
```

Each run requires a **new** output directory; the default is `outputs/run_TIMESTAMP`. Existing output directories are never deleted or overwritten. The output contains `01_optimisation`, `02_sequence`, `03_raw`, `03_reconstruction`, `04_model` and `05_analysis`. `02_sequence/config_used.json` and the manifest capture the actual sequence settings. The `--config` option accepts the Day 1 JSON; the pipeline overrides b-values, fat method, number of slices (one), TE, and, in `single` mode, the direction list. The pipeline uses a fixed TE of 60 ms by default; `--te-ms` changes that value. The standalone JSON compiler also accepts `"te_ms": "min"` to calculate a common minimum TE, but the pipeline does not use automatic minimum TE. The actual TE is recorded in the sequence manifest. The six-direction mode compiles the directions in the JSON and costs considerably more simulation time; use a JSON with six independent directions for a full-rank direction set.

Other options control the optimiser's candidate b-values, number retained, SNR, seed and CPU threads; the preparation method (`none`, `chess`, `spir`, `spair`, `stir`); flow or static phantom; POCS iterations; and signal-mask threshold. Run `bash pipeline/run_simulated.sh --help` for defaults. The compiler still checks sequence timing and rejects incompatible settings; scanner safety, RF/SAR and scanner-specific physical limits require independent validation.

The pipeline reads `ivs.phantom` and `outer.phantom` from `~/material/data/phantoms` (or `--phantom-dir`). If either is missing, it downloads that file from the public [Zenodo record 24591782](https://zenodo.org/records/24591782), the same source as the Day 2 setup. It requires the workshop image's Python/ED_MRI/TADRED, PyPulseq, Julia and KomaMRI packages; it does not open a GUI or install packages during the run. Keep the team's compiler, Day 2 reconstruction code and the `pipeline/` folder with the submission.

### 1. Optimise b-values

The default candidates are the twelve **distinct** b-values from the Hannover scan, not the two values in the current Day 1 config. TADRED selects 500, 750 and 1000 s/mm² for the illustrative monoexponential model, SNR 30 and ADC prior 0.0002–0.003 mm²/s. The pipeline adds b=0 for the actual acquisition because the optimiser assumes known S0. These settings are not an IVIM or tensor-protocol optimisation, nor proof of a globally optimal clinical protocol.

![Example b-value optimisation](pipeline/figures/01_optimisation.png)

### 2. Compile the Pulseq sequences

The example uses b=0 plus three selected b-values, one direction, a single slice and TE=60 ms. One `.seq` is written per encoding, with a manifest and b-value/direction sidecars. Nominal b-values do not include all imaging-gradient cross terms.

![Example compiled encodings](pipeline/figures/02_sequence.png)

### 3. Simulate and reconstruct

KomaMRI simulates each compiled sequence on the organiser IVS + outer phantom; the example retains the IVS flow motion. Each raw ISMRMRD file is reconstructed with the selected interpolation followed by POCS partial-Fourier reconstruction. Panels use a common display scale. The run does not simulate a hardware delay or apply navigator correction.

![Example reconstructed b=0 and highest-b images](pipeline/figures/03_reconstruction.png)

### 4. Fit an apparent ADC

Direction-averaged magnitudes are normalised by b=0 and fitted to the single-echo monoexponential model with bounded least squares. The `adc_map.nii.gz` and `adc_model.npz` files preserve the results; this is not a tensor or T2* fit.

![Example apparent ADC map](pipeline/figures/04_model.png)

### 5. Exploratory mask and QC

The mask thresholds b=0 intensity, applies 2D morphological cleanup and keeps the largest component. `signal_mask.nii.gz` and `metrics.json` report the mask, finite/nonzero image flags and mean signal by encoding. In the example no volumes were flagged, but this limited check cannot establish that the acquisition or segmentation is correct. The mask contains general signal-producing tissue; it is not a placenta-specific segmentation.

![Example signal mask and image QC](pipeline/figures/05_analysis.png)

## Intermediate results: what happens inside the run

Each new run saves these diagnostic PNGs alongside the corresponding data. The example figures below are from the same default flow-phantom run shown above. They show the **implemented single-echo demonstration**; they do not add navigator correction, Brownian diffusion, T2* fitting, tensor fitting or placenta-specific segmentation to that run.

### Training data and b-value selection

For each synthetic training voxel, the optimiser draws an ADC from 0.0002–0.003 mm²/s and evaluates \(S(b)=e^{-bD}\), taking the baseline signal to be exactly one. Independent Gaussian noise is added to real and imaginary channels, and their magnitude gives Rician-noisy samples. The figure regenerates example training samples using the saved seed and settings; it does not show the neural network's predictions. TADRED uses the training library to choose individual measurements. As explained above, the compiler also includes a b=0 acquisition.

![Optimisation training signals](pipeline/figures/06_training_data.png)

The PNG is `01_optimisation/training_data.png`; the candidates, chosen indices, prior, noise level and seed are saved in `optimisation.json`. The separate optimisation figure above shows the selection itself.

### Exported sequence

The compiler uses those b-values and the chosen direction(s), fat-preparation option, TE and geometry to build Pulseq files. This figure reads the actual exported highest-b sequence: the first three panels show logical gradients Gx/Gy/Gz, the fourth shows RF magnitude, and the fifth marks ADC sample times. The initial ADC train includes navigators; the later train contains imaging readouts. The figure is a waveform inspection, not a scanner safety assessment. Sequence parameters and the ordered mapping from sequence files to b-values and directions are stored in `02_sequence/config_used.json` and `pipeline_manifest.json`.

![Exported RF, gradients and ADC timing](pipeline/figures/07_waveforms.png)

The diagnostic PNG is `02_sequence/waveforms.png`.

### Phantom and raw simulation

The organiser's IVS and outer-tissue phantoms are combined and centred along y. The IVS flow motion is retained by default; `--motion static` disables motion. The next plot shows initial spin positions coloured by the stored relative proton-density value. It is a projection and does not display the motion over time. KomaMRI simulates each `.seq` on this phantom, writing one ISMRMRD raw file per encoding under `03_raw/`.

![Input phantom spin positions](pipeline/figures/08_phantom.png)

The diagnostic PNG is `03_raw/phantom.png`. The default phantom has no added fat; changing `--fat` modifies the sequence preparation, not the phantom composition.

### Raw samples, regridding and partial Fourier

The figure below uses the highest-b raw acquisition and excludes navigator lines. It displays the acquired imaging trajectories, kx coordinates in one central-ky readout, and the raw signal magnitude along that readout. During readout ramps, kx positions are not equally spaced even though ADC sampling is uniform in time. The lower-right panel compares the real part of the original samples with the real part after the same selected interpolation used by the reconstruction. The reconstruction interpolates the complex signal; the real part is plotted for readability.

![Raw trajectories, sampling and interpolation](pipeline/figures/09_raw_regridding.png)

The PNG is `03_reconstruction/raw_and_regridding.png`. The next figure shows log-magnitude regridded k-space, a zero-filled inverse FFT and the POCS result, using a common image scale for the latter two. POCS estimates phase from the symmetric central ky region, alternates a phase projection with a Fourier transform, and restores acquired complex samples at every iteration. The number of iterations is set by `--pocs`. No gradient-delay mismatch or navigator phase correction is applied in this pipeline run.

![Partial Fourier stages](pipeline/figures/10_partial_fourier.png)

The PNG is `03_reconstruction/partial_fourier.png`; `images.npz` contains the complex POCS images and ky sampling masks.

### Signal by b-value and apparent-ADC fit

The modelling stage takes image magnitudes and averages measurements sharing each b-value. The images below use one common scale derived from b=0, making the visual signal differences comparable. With `--directions six`, these are direction-averaged shell images; the default run has one direction.

![Direction-averaged reconstructed shells](pipeline/figures/11_shell_images.png)

For each foreground pixel, the signal is divided by its b=0 value and a bounded least-squares fit estimates \(D\) in \(S/S_0=e^{-bD}\). The plot below chooses a foreground pixel whose fitted value is close to the mask median and compares its measurements with its fitted curve. Because this KomaMRI Bloch simulation does not include Brownian diffusion, the fitted map is an *apparent* result influenced by motion, phase and reconstruction; it is not a validated tissue diffusivity measurement.

![Example fitted signal curve](pipeline/figures/12_voxel_fit.png)

These plots are `04_model/shell_images.png` and `04_model/voxel_fit.png`; the arrays and fitted map are in `adc_model.npz` and `adc_map.nii.gz`.

### Mask construction and QC

The mask is made in 2D from the b=0 image. The four panels show the original magnitude, thresholding above a chosen fraction of its 99th percentile, binary closing plus hole filling, and the largest connected component. `--mask-threshold` sets the fraction, which is saved in `05_analysis/metrics.json`. The plotting script verifies that its reconstructed steps match the saved mask.

![Signal-mask intermediate steps](pipeline/figures/13_mask_steps.png)

The diagnostic PNG is `05_analysis/mask_steps.png`. As shown in the overview above, the run records mean magnitude by encoding and flags only nonfinite or zero images. This signal mask may include multiple tissues, and passing those basic checks does not establish placenta segmentation accuracy or the absence of motion artifacts.


## Integrated pipeline modes and ADC diagnostics

The root `run_pipeline.sh` supports two explicit modes:

```bash
bash run_pipeline.sh --mode simulate --output /tmp/new-phantom-run
bash run_pipeline.sh --mode replay --output-dir /tmp/saved-phantom-run
```

`simulate` is the default; it optimises the candidate b-values, compiles new sequences, simulates and reconstructs their raw signals, and writes the example plots and exploratory QC. `replay` packages and reconstructs the already-saved b=0 and b=500 flow-only simulations; it does **not** run KomaMRI. Their inputs, number of slices, and reconstruction methods differ, so their output maps should not be interpreted as identical experiments.

The simulation mode saves both `04_model/adc_map.nii.gz` (the non-negative, multi-b monoexponential fit) and `04_model/signed_two_point_apparent_adc.nii.gz` (the signed estimate using b=0 and the largest acquired b-value). `04_model/signed_adc_diagnostic.png` displays both maps and the signal ratio, and `05_analysis/metrics.json` records the fraction of valid two-point estimates that are negative. A negative value means the high-b magnitude exceeded b=0; it is a diagnostic signal change, not a negative physical diffusivity. ![Signed two-point diagnostic compared with the bounded multi-b fit](pipeline/figures/14_signed_adc.png)

The replay mode retains its original signed b=0/500 diagnostic. The KomaMRI Bloch simulation used here does not model Brownian diffusion, so neither apparent map is a validated tissue ADC.

The two candidate-grid experiments are preserved as separate notebooks: `day1/placenta_b_optimisation.ipynb` uses the 19-value IVIM example and compares known and fitted baseline signal; `day1/placenta_b_optimisation_hannover.ipynb` uses the 12-value Hannover example. The default simulated pipeline currently uses the Hannover grid. Their different selected subsets reflect different candidate sets and assumptions, and must not be directly treated as competing clinical protocols.

Day 3's completed modelling notebooks and Day 4's multi-echo QC/segmentation notebook remain available separately. They are not yet connected to the single-echo simulated pipeline. In particular, the pipeline's 2D signal mask is not the Day 4 placenta-specific segmentation. The `merge_archive/` folder preserves both sides of the previously unresolved local Day 3 notebook conflicts for review.
