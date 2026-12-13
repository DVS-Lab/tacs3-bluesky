"""Condition-blind segmentation and independent filtering; no behavioral logic.

process_record returns continuous arrays for each padding mode, cut intervals,
and segment IDs. assess_epoch checks the entire displayed interval and all fixed
reference contributions. Neither function can choose reference channels or see
outcomes. Numerical qualification does not establish artifact-free neural EEG.
"""
from pathlib import Path
import json
import numpy as np
from scipy import signal

CONFIG=json.loads(Path(__file__).with_name('method_config.json').read_text())

def supplementary_ocular_events(filtered,fs,names,cfg=CONFIG):
    """Conservative ocular-like event candidates; physical frontal dominance.

    Input is physical, acquisition-reference0.1–30Hz EEG, BEFORE average
    reference. Dominance relative to average-referenced frontal channels would
    mislabel genuinely shared frontal/Fp1 signals through reference attenuation.
    """
    fp=names.index('Fp1');roi=[names.index(c) for c in cfg['roi_screen_channels']]
    smooth=signal.sosfiltfilt(signal.butter(2,10,btype='lowpass',fs=fs,output='sos'),filtered,axis=0)
    ocular=smooth[:,fp]-np.median(smooth[:,fp]);half=round(cfg['additional_ocular_half_window_sec']*fs)
    peaks,properties=signal.find_peaks(np.abs(ocular),height=cfg['additional_ocular_fixed_peak_uv'],prominence=cfg['additional_ocular_prominence_uv'],distance=max(1,round(.25*fs)))
    events=[]
    for i,peak in enumerate(peaks):
        a=max(0,peak-half);b=min(len(smooth),peak+half+1);x=ocular[a:b];fpptp=float(np.ptp(x));spread=[];metrics=[]
        for c in roi:
            y=smooth[a:b,c];p=float(np.ptp(y));corr=float(np.corrcoef(x,y)[0,1]) if np.std(x)>1e-12 and np.std(y)>1e-12 else 0.
            ratio=fpptp/p if p>0 else float('inf')
            if p>=cfg['additional_ocular_physical_frontal_min_ptp_uv'] and abs(corr)>=cfg['additional_ocular_correlation'] and ratio>=cfg['additional_ocular_physical_dominance_ratio']:spread.append(names[c])
            metrics.append({'channel':names[c],'physical_ptp_uv':p,'correlation':corr,'Fp1_physical_dominance_ratio':ratio})
        if spread:events.append({'sample':int(peak),'start':int(a),'stop':int(b),'peak_uv':float(abs(ocular[peak])),'prominence_uv':float(properties['prominences'][i]),'Fp1_ptp_uv':fpptp,'roi_spread_channels':spread,'physical_frontal_metrics':metrics})
    return events

def runs(mask):
    delta=np.diff(np.r_[False,np.asarray(mask,bool),False].astype(int))
    return list(zip(np.flatnonzero(delta==1),np.flatnonzero(delta==-1)))

def screen_windows(raw, filtered, fs, cfg=CONFIG):
    """Half-open sample intervals; includes short final window and cross-window jumps."""
    width=round(cfg['screen_window_sec']*fs);intervals=[]
    for a in range(0,len(raw),width):
        b=min(len(raw),a+width);rr=raw[a:b];ff=filtered[a:b];reasons=[]
        if not np.isfinite(rr).all():reasons.append('nonfinite')
        if len(rr)>1:
            if np.any(np.ptp(rr,axis=0)>cfg['gross_raw_window_ptp_uv']):reasons.append('gross_raw_range')
            if np.any(np.abs(np.diff(raw[max(0,a-1):b],axis=0))>cfg['sample_step_uv']):reasons.append('raw_step')
            if np.any(np.ptp(ff,axis=0)>cfg['filtered_window_ptp_uv']):reasons.append('filtered_range')
            if np.any(np.abs(np.diff(filtered[max(0,a-1):b],axis=0))>cfg['sample_step_uv']):reasons.append('filtered_step')
            if np.any(np.std(ff,axis=0)<cfg['flat_std_uv']):reasons.append('filtered_flat')
        else:reasons.append('insufficient_window_samples')
        if reasons:intervals.append({'start':int(a),'stop':int(b),'reasons':reasons})
    return intervals

def padded_filter(x, fs, mode, cfg=CONFIG):
    """Center each segment, then filter only that segment and its continuation."""
    n=round(cfg['padding_duration_sec']*fs)
    y=x-np.mean(x,axis=0,keepdims=True)
    if mode=='reflect':p=np.pad(y,((n,n),(0,0)),mode='reflect')
    elif mode=='constant':p=np.pad(y,((n,n),(0,0)),mode='edge')
    elif mode=='linear':
        width=min(len(y),max(2,round(cfg['padding_linear_fit_sec']*fs)))
        tt=np.arange(width)/fs;tt-=tt.mean();den=(tt**2).sum()
        left=np.sum(tt[:,None]*(y[:width]-y[:width].mean(0)),axis=0)/den
        right=np.sum(tt[:,None]*(y[-width:]-y[-width:].mean(0)),axis=0)/den
        p=np.concatenate([y[0]+np.arange(-n,0)[:,None]/fs*left,y,y[-1]+np.arange(1,n+1)[:,None]/fs*right])
    else:raise ValueError(mode)
    sos=signal.butter(cfg['filter_order'],[cfg['highpass_hz'],cfg['lowpass_hz']],btype='bandpass',fs=fs,output='sos')
    return signal.sosfiltfilt(sos,p,axis=0)[n:n+len(y)]

def process_record(raw, fs, names, cfg=CONFIG, extra_cut_intervals=None):
    raw=np.asarray(raw,float)
    if raw.ndim!=2 or raw.shape[1]!=len(names):raise ValueError('Invalid channel matrix')
    refs=[names.index(c) for c in cfg['reference_channels']]
    sos=signal.butter(cfg['filter_order'],[cfg['highpass_hz'],cfg['lowpass_hz']],btype='bandpass',fs=fs,output='sos')
    original=signal.sosfiltfilt(sos,np.nan_to_num(raw),axis=0)
    intervals=screen_windows(raw[:,refs],original[:,refs],fs,cfg)
    stride=round(cfg['additional_filtered_range_stride_sec']*fs)
    for seconds in cfg['additional_filtered_range_windows_sec']:
        width=round(seconds*fs)
        for a in range(0,len(raw)-width+1,stride):
            b=a+width
            if np.any(np.ptp(original[a:b,refs],axis=0)>cfg['additional_filtered_range_limit_uv']):
                intervals.append({'start':int(a),'stop':int(b),'reasons':[f'conservative_filtered_{seconds:g}s_range']})
    # Native trend CHANGES catch slow large ramps whose passband amplitude is
    # modest. Median blocks resist narrow ERPs/alpha; a steady smooth trend is
    # not rejected solely because its raw amplitude or slope is large.
    block=round(cfg['native_trend_block_sec']*fs);nblocks=len(raw)//block
    if nblocks>=3:
        medians=np.median(raw[:nblocks*block,refs].reshape(nblocks,block,len(refs)),axis=1)
        slopes=np.diff(medians,axis=0)/cfg['native_trend_block_sec']
        changes=np.abs(np.diff(slopes,axis=0))
        for index in np.flatnonzero(np.any(changes>cfg['native_trend_change_uv_per_sec'],axis=1)):
            intervals.append({'start':int(index*block),'stop':int((index+3)*block),'reasons':['native_median_trend_change']})
    for interval in extra_cut_intervals or []:
        a=max(0,int(interval['start']));b=min(len(raw),int(interval['stop']))
        if b>a:intervals.append({'start':a,'stop':b,'reasons':interval.get('reasons',['ocular_spread_cut'])})
    bad=np.zeros(len(raw),bool)
    for row in intervals:bad[row['start']:row['stop']]=True
    arrays={mode:np.full_like(raw,np.nan) for mode in cfg['padding_modes']}
    segment_id=np.full(len(raw),-1,int);segments=[]
    guard=round(cfg['minimum_segment_boundary_guard_sec']*fs)
    for j,(a,b) in enumerate(runs(~bad)):
        can_filter=b-a>2*guard+round((cfg['epoch_sec'][1]-cfg['epoch_sec'][0])*fs)
        info={'segment_id':j,'start':int(a),'stop':int(b),'duration_sec':float((b-a)/fs),'long_enough_for_guarded_epoch':bool(can_filter),'core_start':int(a+guard),'core_stop':int(max(a+guard,b-guard))}
        if can_filter:
            for mode in arrays:arrays[mode][a:b]=padded_filter(raw[a:b],fs,mode,cfg)
            segment_id[a:b]=j
        segments.append(info)
    return {'arrays':arrays,'original_filtered':original,'cut_intervals':intervals,'segments':segments,'segment_id':segment_id,'names':list(names),'fs':float(fs),'config':cfg}

def assess_epoch(result, center, cfg=None, sample_positions=None, epoch_times=None):
    cfg=result['config'] if cfg is None else cfg;fs=result['fs'];names=result['names']
    offsets=np.arange(round(cfg['epoch_sec'][0]*fs),round(cfg['epoch_sec'][1]*fs)+1)
    times=offsets/fs if epoch_times is None else np.asarray(epoch_times,float)
    positions=np.asarray(center+times*fs if sample_positions is None else sample_positions,float)
    if len(positions)!=len(times):raise ValueError('epoch_times and sample_positions must have equal length')
    ix=np.arange(int(np.floor(positions.min())),int(np.ceil(positions.max()))+1)
    event_position=float(np.interp(0,times,positions))
    native_times=(ix-event_position)/fs
    baseline=(native_times>=cfg['baseline_sec'][0])&(native_times<cfg['baseline_sec'][1])
    info={'pass':False,'reason':'','segment_id':None,'padding_max_disagreement_uv':None,'padding_max_score_disagreement_uv':None}
    if ix[0]<0 or ix[-1]>=len(result['segment_id']):info['reason']='outside_recording';return info,None
    sid=result['segment_id'][ix];unique=np.unique(sid)
    if len(unique)!=1 or unique[0]<0:info['reason']='no_single_filterable_segment';return info,None
    segment=result['segments'][unique[0]];info['segment_id']=int(unique[0])
    if ix[0]<segment['core_start'] or ix[-1]>=segment['core_stop']:info['reason']='segment_boundary_guard';return info,None
    refs=[names.index(c) for c in cfg['reference_channels']];roi=[names.index(c) for c in cfg['roi_screen_channels']];f3=names.index(cfg['target_channel'])
    epochs={};checks=[]
    for mode,arr in result['arrays'].items():
        unref=arr[ix];clean=unref-unref[:,refs].mean(1,keepdims=True)
        epochs[mode]=np.interp(positions,ix,clean[:,f3])
        combined=np.concatenate([unref[:,refs],clean[:,[f3]]],axis=1)
        checks.append(combined-combined[baseline].mean(0))
    differences=np.ptp(np.stack(checks),axis=0)
    info['padding_max_disagreement_uv']=float(differences.max())
    score_disagreement=[]
    for lo,hi in cfg['score_windows_sec']:
        mask=(native_times>=lo)&(native_times<hi)
        score_disagreement.append(float(np.ptp(np.stack([x[mask].mean(0) for x in checks]),axis=0).max()))
    info['padding_max_score_disagreement_uv']=max(score_disagreement)
    if info['padding_max_disagreement_uv']>cfg['padding_baseline_corrected_max_disagreement_uv'] or info['padding_max_score_disagreement_uv']>cfg['padding_score_disagreement_uv']:
        info['reason']='padding_sensitivity';return info,epochs
    arr=result['arrays'][cfg['primary_padding_mode']][ix];clean=arr-arr[:,refs].mean(1,keepdims=True)
    for x in [arr[:,refs],clean[:,roi]]:
        if np.any(np.ptp(x,axis=0)>cfg['local_epoch_ptp_uv']) or np.any(np.abs(np.diff(x,axis=0))>cfg['local_epoch_step_uv']):
            info['reason']='local_amplitude_or_step';return info,epochs
    info['pass']=True
    return info,epochs
