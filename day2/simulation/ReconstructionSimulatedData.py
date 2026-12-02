# ---
# jupyter:
#   jupytext:
#     formats: py:percent
#     text_representation:
#       extension: .py
#       format_name: percent
#       format_version: '1.3'
#       jupytext_version: 1.19.6
#   kernelspec:
#     display_name: Python 3 (ipykernel)
#     language: python
#     name: python3
# ---

# %% [markdown] editable=true deletable=true slideshow={"slide_type": ""}
# # STEP 4
# Navigator-only EPI phase correction
# The delayed flow-only signal is reconstructed using the original, nominal trajectory in every case. A linear phase mismatch is fitted from the delayed b=0 navigators and applied to both b=0 and b=500 imaging data. No delayed-file trajectory or simulation-truth delay is used for reconstruction. The original flow-only signal, also reconstructed on the nominal trajectory, is shown as a visual reference only.
#
# The navigator fit is applied after ramp-sampling interpolation in the readout image domain. It corrects an approximately linear even–odd phase mismatch; it is not a physical estimate of the time delay and does not model its changing displacement on the ramps. This is an approximation whose effectiveness should be checked in the images. The navigators occur before refocusing; the sign of the correction used here was checked against this simulation.

# %%
from pathlib import Path
import h5py, numpy as np, matplotlib.pyplot as plt
import xml.etree.ElementTree as ET
from scipy.linalg import cho_factor, cho_solve

DATA = Path('/home/mri/team/day2/simulation')  # workshop Docker paths
OUT = Path('/tmp/simple_delay_recon')          # set to a mounted folder to persist outputs
OUT.mkdir(parents=True, exist_ok=True)
SLICE = 2  # choose a slice label 0–4
NAV_FLAG = 1 << 22

# Files 1 and 2 correspond to b=500 and b=0 in the simulation notebook.
def load_mrd(path):
    with h5py.File(path) as f:
        records=f['dataset/data'][:]
        header=ET.fromstring(f['dataset/xml'][0])
    ns={'m':'http://www.ismrm.org/ISMRMRD'}
    def read(tag): return float(header.find('.//m:encoding/m:encodedSpace/'+tag,ns).text)
    params={e.find('m:name',ns).text: float(e.find('m:value',ns).text)
            for e in header.findall('.//m:userParameterDouble',ns)}
    geometry=(int(read('m:matrixSize/m:x')),int(read('m:matrixSize/m:y')),
              read('m:fieldOfView_mm/m:x')/1000,read('m:fieldOfView_mm/m:y')/1000)
    return records,geometry,np.array([params['KomaTrajectoryScaleX'],params['KomaTrajectoryScaleY'],params['KomaTrajectoryScaleZ']])

def data_and_trajectory(rec,scale):
    h=rec['head']; n=int(h['number_of_samples']); d=int(h['trajectory_dimensions'])
    if int(h['active_channels']) != 1 or d != 3: raise ValueError('Expected one channel and three trajectory coordinates')
    values=rec['data'].reshape(n,2); signal=values[:,0]+1j*values[:,1]
    return signal,rec['traj'].reshape(n,d)*scale

def signal_only(rec):
    h=rec['head']; n=int(h['number_of_samples'])
    if int(h['active_channels'])!=1: raise ValueError('Expected one channel')
    values=rec['data'].reshape(n,2)
    return values[:,0]+1j*values[:,1]

def validate_pair(original,delayed):
    a,geo,_=original; b,geo2,_=delayed
    if geo != geo2 or len(a) != len(b): raise ValueError('Geometry or acquisition count differs')
    for i,(u,v) in enumerate(zip(a,b)):
        h,g=u['head'],v['head']
        for key in ('idx','flags','number_of_samples','active_channels','trajectory_dimensions','sample_time_us'):
            if not np.array_equal(h[key],g[key]): raise ValueError(f'Acquisition {i} differs: {key}')
    print(f'Validated {len(a)} paired acquisitions; geometry, labels and flags match.')



# %% [markdown]
# Fit the baseline navigators
# The delayed b=0 signal is aligned using the nominal trajectory. Two positive-polarity navigators are averaged and compared with the negative-polarity navigator after a 1D inverse FFT. A weighted linear phase is fitted within the strongest contiguous signal region. The fit uses preliminary linear interpolation on the full readout, including ramps; the imaging reconstruction below uses Kaiser–Bessel interpolation.

# %%
def navigator_fit(original,delayed,slice_id):
    a,geo,scale=original; b,_,sd=delayed; nx,_,fx,_=geo
    grid=(np.arange(nx)-nx//2)/fx; profiles={1:[],-1:[]}
    for old,new in zip(a,b):
        h=old['head']
        if int(h['idx']['slice'])!=slice_id or not(int(h['flags']) & NAV_FLAG): continue
        _,t=data_and_trajectory(old,scale); signal=signal_only(new)
        x=t[:,0]; order=np.argsort(x); x=x[order]; signal=signal[order]
        y=np.interp(grid,x,signal.real,left=0,right=0)+1j*np.interp(grid,x,signal.imag,left=0,right=0)
        profiles[1 if t[-1,0]>t[0,0] else -1].append(y)
    if len(profiles[1])!=2 or len(profiles[-1])!=1: raise ValueError('Expected +, -, + navigators')
    def ifft1(v): return np.fft.fftshift(np.fft.ifft(np.fft.ifftshift(v),norm='ortho'))
    p=ifft1((profiles[1][0]+profiles[1][1])/2); m=ifft1(profiles[-1][0])
    cross=p*m.conj(); weight=np.abs(p)*np.abs(m); x=(np.arange(nx)-nx//2)/nx
    selected=np.flatnonzero(weight>0.1*weight.max())
    if not len(selected): raise ValueError('Navigator signal is zero')
    groups=np.split(selected,np.where(np.diff(selected)>1)[0]+1)
    ix=max(groups,key=lambda g:weight[g].sum())
    if len(ix)<8: raise ValueError('Navigator has too few reliable points')
    phi=np.unwrap(np.angle(cross[ix])); a,b=np.polyfit(x[ix],phi,1,w=np.sqrt(weight[ix]))
    residual=phi-(a*x[ix]+b); rmse=np.sqrt(np.average(residual**2,weights=weight[ix]))
    plotphase=np.angle(cross)+2*np.pi*np.round((a*x+b-np.angle(cross))/(2*np.pi))
    return x,plotphase,ix,a,b,residual,rmse

original_b0=load_mrd(DATA/'raw_2_flowonly.mrd'); delayed_b0=load_mrd(DATA/'delayed/raw_2_flowonly.mrd')
validate_pair(original_b0,delayed_b0)
x,phi,ix,slope,offset,residual,rmse=navigator_fit(original_b0,delayed_b0,SLICE)
fig,ax=plt.subplots(1,2,figsize=(11,3.5),constrained_layout=True)
excluded=np.ones(len(x),bool); excluded[ix]=False
ax[0].scatter(x[excluded],phi[excluded],s=12,c='0.75',label='excluded')
ax[0].scatter(x[ix],phi[ix],s=13,label='fitted points')
ax[0].plot(x,slope*x+offset,color='tab:red',label='weighted linear fit')
ax[0].set(xlabel='Readout x / FOV',ylabel='Relative phase (rad)',title=f'Slice {SLICE}: slope {slope:.3f} rad/FOV, offset {offset:.3f} rad'); ax[0].legend()
ax[1].axhline(0,color='tab:red'); ax[1].scatter(x[ix],residual,s=13)
ax[1].set(xlabel='Readout x / FOV',ylabel='Residual (rad)',title=f'Weighted RMSE {rmse:.4f} rad; {len(ix)} points')
fig.savefig(OUT/f'slice{SLICE}_navigator_only_fit.png',dpi=160); plt.show()
print(f'Navigator fit (applied to imaging): slope={slope:.5f} rad/FOV; offset={offset:.5f} rad; RMSE={rmse:.5f} rad')


# %% [markdown] editable=true deletable=true slideshow={"slide_type": ""}
# Regrid nominal trajectory and apply navigator correction
# The same original trajectory and common supported kx region are used for each reconstruction. Compact Kaiser–Bessel radial-basis interpolation maps the nonuniform native readout samples to a Cartesian kx grid. The fitted phase is then applied symmetrically to the two readout polarities in readout image space. No delayed-trajectory values are read or used.

# %%
def ifft2c(k):
    return np.fft.fftshift(np.fft.ifft2(np.fft.ifftshift(k),norm='ortho'))

def kaiser_bessel(u,width=4.0,beta=8.6):
    # Compact radial basis kernel in units of Cartesian k-space grid spacing.
    z=2*np.abs(u)/width; out=np.zeros_like(z,dtype=float); inside=z<1
    out[inside]=np.i0(beta*np.sqrt(1-z[inside]**2))/np.i0(beta)
    return out

_interpolation_cache={}
def kb_interpolate(x,signal,grid,dx):
    # x must be increasing. K c = signal; interpolation is K(target, x) c.
    # A tiny relative ridge protects against near-coincident sampling locations.
    key=(np.round(x/dx,5).tobytes(),np.round(grid/dx,5).tobytes())
    if key not in _interpolation_cache:
        native=x/dx; targets=grid/dx
        matrix=kaiser_bessel(native[:,None]-native[None,:])
        matrix.flat[::len(x)+1] += 1e-10
        fact=cho_factor(matrix,lower=True,check_finite=True)
        eval_matrix=kaiser_bessel(targets[:,None]-native[None,:])
        norm=eval_matrix@cho_solve(fact,np.ones(len(x)))
        valid=(grid>=x[0]) & (grid<=x[-1]) & (np.abs(norm)>1e-8)
        _interpolation_cache[key]=(fact,eval_matrix,norm,valid)
    fact,eval_matrix,norm,valid=_interpolation_cache[key]
    out=np.zeros(len(grid),complex)
    out[valid]=(eval_matrix[valid]@cho_solve(fact,signal))/norm[valid]
    return out

def ifft1c(x): return np.fft.fftshift(np.fft.ifft(np.fft.ifftshift(x),norm='ortho'))
def fft1c(x): return np.fft.fftshift(np.fft.fft(np.fft.ifftshift(x),norm='ortho'))

def reconstruct(original,delayed,slice_id,signal_mode='delayed',apply_correction=False):
    orig,geometry,scale=original; delayed_records=delayed[0]
    nx,ny,fx,fy=geometry; grid=(np.arange(nx)-nx//2)/fx
    xx=(np.arange(nx)-nx//2)/nx
    k=np.zeros((nx,ny),complex); mask=np.zeros(ny,bool)
    for old,new in zip(orig,delayed_records):
        h=old['head']
        if int(h['idx']['slice'])!=slice_id or int(h['flags']) & NAV_FLAG: continue
        s0,t0=data_and_trajectory(old,scale)
        signal=s0 if signal_mode=='original' else signal_only(new)
        tx=t0[:,0]; polarity=1 if tx[-1]>tx[0] else -1
        row=int(np.rint(np.mean(t0[:,1])*fy))+ny//2
        if not (0<=row<ny) or mask[row]: raise ValueError(f'Unexpected/duplicate ky row {row}')
        order=np.argsort(tx); x=tx[order]
        if np.any(np.diff(x)<=0): raise ValueError('Nonmonotonic kx')
        line=kb_interpolate(x,signal[order],grid,1/fx)
        if apply_correction:
            line=fft1c(ifft1c(line)*np.exp(-0.5j*polarity*(slope*xx+offset)))
        k[:,row]=line; mask[row]=True
    if not mask.any(): raise ValueError('No imaging echoes in this slice')
    return k,ifft2c(k),mask



# %% [markdown]
# Zero-filled and POCS images
# POCS estimates image phase independently from the central symmetric ky band in each volume. Each iteration restores the acquired complex samples. POCS addresses partial Fourier; the navigator fit supplies the even–odd phase correction.

# %% editable=true deletable=true slideshow={"slide_type": ""}
def fft2c(im):
    return np.fft.fftshift(np.fft.fft2(np.fft.ifftshift(im),norm='ortho'))

def pocs(k,mask,iterations=24):
    ny=k.shape[1]; c=ny//2
    if not mask[c]: raise ValueError('Center ky line missing')
    radius=0
    while c-radius-1>=0 and c+radius+1<ny and mask[c-radius-1] and mask[c+radius+1]: radius+=1
    if radius<2: raise ValueError('Insufficient symmetric ky overlap for phase estimation')
    low=np.zeros_like(k); low[:,c-radius:c+radius+1]=k[:,c-radius:c+radius+1]
    phase=np.exp(1j*np.angle(ifft2c(low))); image=ifft2c(k)
    for _ in range(iterations):
        updated=fft2c(phase*np.real(phase.conj()*image))
        updated[:,mask]=k[:,mask]
        image=ifft2c(updated)
    return image

results={}
fig,axes=plt.subplots(2,4,figsize=(15,6),constrained_layout=True)
for r,(index,b) in enumerate(((2,0),(1,500))):
    original=load_mrd(DATA/f'raw_{index}_flowonly.mrd')
    delayed=load_mrd(DATA/'delayed'/f'raw_{index}_flowonly.mrd')
    validate_pair(original,delayed)
    kr,ref,mask=reconstruct(original,delayed,SLICE,'original',False)
    ku,unc,mask_u=reconstruct(original,delayed,SLICE,'delayed',False)
    kc,cor,mask_c=reconstruct(original,delayed,SLICE,'delayed',True)
    assert np.array_equal(mask,mask_u) and np.array_equal(mask,mask_c)
    p_unc=pocs(ku,mask); p_cor=pocs(kc,mask)
    vmax=np.percentile(np.abs(ref),99.5)
    for ax,img,title in zip(axes[r],(ref,unc,cor,p_cor),
                ('original reference','delayed: no correction','delayed: navigator corrected','navigator corrected + POCS')):
        ax.imshow(np.abs(img).T,origin='lower',cmap='gray',vmin=0,vmax=vmax,aspect='equal')
        ax.set_title(f'b={b}: {title}',fontsize=9); ax.axis('off')
    norm=np.linalg.norm(np.abs(ref))
    err_u=np.linalg.norm(np.abs(unc)-np.abs(ref))/norm
    err_c=np.linalg.norm(np.abs(cor)-np.abs(ref))/norm
    print(f'b={b}: {mask.sum()}/{len(mask)} ky lines; relative magnitude difference to reference: {err_u:.4f} -> {err_c:.4f}')
    print('  Difference is not an independent measurement of ghost level.')
    assert np.allclose(fft2c(p_cor)[:,mask],kc[:,mask],rtol=1e-10,atol=1e-8)
    results.update({f'b{b}_reference_image':ref,f'b{b}_uncorrected_image':unc,f'b{b}_corrected_image':cor,
        f'b{b}_uncorrected_kspace':ku,f'b{b}_corrected_kspace':kc,
        f'b{b}_uncorrected_pocs':p_unc,f'b{b}_corrected_pocs':p_cor,f'b{b}_ky_mask':mask})
fig.savefig(OUT/f'slice{SLICE}_navigator_only_comparison.png',dpi=160)
np.savez_compressed(OUT/f'slice{SLICE}_navigator_only_recon.npz',**results)
plt.show()
print('Saved to',OUT)


# %% [markdown]
# # STEP 3
# Compare b=0 and b=500 flow-only signal
# This cell reconstructs the original (non-delayed) raw_2_flowonly.mrd (b=0) and raw_1_flowonly.mrd (b=500) using their nominal trajectories, the same Kaiser–Bessel interpolation, and optional POCS. Both magnitude images use the same display scale. No navigator correction is applied to these nominal, non-delayed datasets.
#
# ROI is an adjustable example, expressed as (x_start, x_stop, y_start, y_stop) in image pixels. It is not verified to be in the IVS or a high-flow region. Replace it using the phantom/flow map or anatomical knowledge before drawing a high-flow conclusion. The ratio is of the ROI mean magnitudes; common b=0 scaling is retained. These are simulated signal magnitudes, not SNR: interpreting SNR also requires a noise estimate. Magnitude ratios in low-signal regions can be unstable.

# %%
from matplotlib.patches import Rectangle

# Set from an independently known IVS/high-flow region, or choose a pixel with x1=x0+1 and y1=y0+1.
ROI = (40, 56, 20, 30)  # (x_start, x_stop, y_start, y_stop); example only
USE_POCS = True

nominal0 = load_mrd(DATA/'raw_2_flowonly.mrd')   # b=0
nominal500 = load_mrd(DATA/'raw_1_flowonly.mrd') # b=500
if nominal0[1] != nominal500[1]:
    raise ValueError('b=0 and b=500 geometries differ')
# Pass each dataset as both arguments: use only its own original samples and nominal trajectory.
k0, zero0, mask0 = reconstruct(nominal0, nominal0, SLICE, signal_mode='original', apply_correction=False)
k500, zero500, mask500 = reconstruct(nominal500, nominal500, SLICE, signal_mode='original', apply_correction=False)
if not np.array_equal(mask0,mask500):
    raise ValueError('The two acquisitions have different ky sampling')
im0 = pocs(k0,mask0) if USE_POCS else zero0
im500 = pocs(k500,mask500) if USE_POCS else zero500
mag0,mag500 = np.abs(im0),np.abs(im500)
x0,x1,y0,y1 = map(int,ROI)
nx,ny=mag0.shape
if not (0<=x0<x1<=nx and 0<=y0<y1<=ny):
    raise ValueError(f'ROI {ROI} is outside the {nx} × {ny} image')
s0=np.mean(mag0[x0:x1,y0:y1]); s500=np.mean(mag500[x0:x1,y0:y1])
if s0<=0: raise ValueError('The baseline ROI has no signal')
ratio=s500/s0
ratio_map=np.full_like(mag0,np.nan)
valid=mag0 > 0.05*mag0.max()
ratio_map[valid]=mag500[valid]/mag0[valid]

fig,axes=plt.subplots(1,4,figsize=(16,4),constrained_layout=True)
vmax=np.percentile(mag0,99.5)
for ax,im,title in zip(axes[:2],(mag0,mag500),('Flow only: b=0 s/mm²','Flow only: b=500 s/mm²')):
    ax.imshow(im.T,origin='lower',cmap='gray',vmin=0,vmax=vmax,aspect='equal')
    ax.add_patch(Rectangle((x0-.5,y0-.5),x1-x0,y1-y0,fill=False,edgecolor='cyan',linewidth=1.5))
    ax.set(title=title,xlabel='Readout pixel',ylabel='Phase-encode pixel')
r=axes[2].imshow(ratio_map.T,origin='lower',cmap='viridis',vmin=0,vmax=1.2,aspect='equal')
axes[2].add_patch(Rectangle((x0-.5,y0-.5),x1-x0,y1-y0,fill=False,edgecolor='cyan',linewidth=1.5))
axes[2].set(title='Magnitude ratio b500 / b0',xlabel='Readout pixel',ylabel='Phase-encode pixel')
fig.colorbar(r,ax=axes[2],fraction=.046,pad=.04)
axes[3].bar(['b=0','b=500'],[1,ratio],color=['0.5','tab:blue'])
axes[3].set(ylabel='ROI mean / b=0 ROI mean',title=f'Example ROI: ratio {ratio:.3f}')
axes[3].axhline(1,color='black',lw=.8); axes[3].set_ylim(0,max(1.15,ratio*1.1))
fig.savefig(OUT/f'slice{SLICE}_flow_signal_attenuation.png',dpi=160)
plt.show()
print(f'Slice {SLICE}; example ROI x={x0}:{x1}, y={y0}:{y1}; POCS={USE_POCS}')
print(f'Mean magnitude: b=0 {s0:.6g}, b=500 {s500:.6g} (simulation units)')
print(f'ROI signal ratio b500/b0 = {ratio:.4f}; signed signal change = {(ratio-1)*100:.1f}%')
print('SNR is not calculated: a noise estimate is required.')
np.savez_compressed(OUT/f'slice{SLICE}_flow_signal_attenuation.npz',
    magnitude_b0=mag0,magnitude_b500=mag500,ratio_map=ratio_map,roi=np.array(ROI),
    roi_mean_b0=s0,roi_mean_b500=s500,roi_ratio=ratio,ky_mask=mask0)

