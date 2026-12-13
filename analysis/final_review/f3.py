"""Raw native coordinates, virtual references and spatial diagnostics only."""
from context import *
from scipy import signal
from concurrent.futures import ProcessPoolExecutor

LABELS = ['F3','FCz','FT7','F4','P4','P3','Fp1','aux']
CUT = '2026-11-18'


def signature(x):
    cov = np.cov(x.T)
    s = np.sqrt(cov.diagonal())
    c = cov / np.maximum(1e-20, s[:,None]*s)
    i, j = np.triu_indices(6,1)
    v, u = np.linalg.eigh(cov[:6,:6])
    v = np.maximum(0,v)
    z = x[:,:6]
    alt = z[:,1:]
    f = z[:,0]
    rest = alt.mean(1)
    ratio = s[0]/np.median(s[1:6])
    link = np.median(c[0,1:6])
    residual = np.std(f-rest*np.cov(f,rest)[0,1]/max(1e-12,np.var(rest,ddof=1)))
    m = dict(relative=ratio,link=link,opposed=bool(ratio>4 and link<-.8),
             sd=s[0],rest=np.median(s[1:6]),rest_r=np.median(c[1:6,1:6][np.triu_indices(5,1)]),
             erank=v.sum()**2/(v@v),pc1=v[-1]/v.sum(),loading=abs(u[0,-1]),
             max_abs_r=np.max(abs(c[i,j])),affine_resid=residual/s[0],
             negative=int((c[i,j]<0).sum()),common=np.median(c[i,j]),
             f3_car=(f-z.mean(1)).std()/s[0], f3_post=(f-z[:,4:6].mean(1)).std()/s[0],
             f3_f4=(f-z[:,3]).std()/s[0], posterior_diff=(z[:,4]-z[:,5]).std()/np.median(s[1:6]),
             sum8=x.sum(1).std()/s[0],sum6=z.sum(1).std()/s[0],
             retained=(z-z.mean(1,keepdims=True)).var(0).mean()/z.var(0).mean(),
             without_f3=(alt-rest[:,None]).var(0).mean()/alt.var(0).mean())
    return m,cov,c


def process(item):
    row, linked = item
    path = ROOT/row['source_file']
    if sha(path)!=row['sha256']:
        raise ValueError('EEG input drift')
    x = pd.read_csv(path,sep=r'\s+',header=None,usecols=range(8),dtype=float).to_numpy()*.001
    order = row['labels'].split(',')
    x = x[:,[order.index(k) for k in LABELS[:7]]+[7]]
    record = dict(file_id=row['file_id'],recording=linked,participant=row['participant'],
                  date=row['collection_date'],task=row['task'],phase=row['phase'],ref=row['reference_filter'],
                  layout=row['labels'],sha256=row['sha256'],source_file=row['source_file'],
                  later=str(row['collection_date'])>CUT,linked=bool(linked))
    matrices, channels, windows, psds = {}, [], [], []
    for stage in ('raw','filtered'):
        if stage=='filtered':
            x = signal.sosfiltfilt(signal.butter(4,[1,45],fs=500,btype='bandpass',output='sos'),x,axis=0)
        m,cov,c = signature(x)
        record.update({stage+'_'+k:v for k,v in m.items()})
        matrices[stage+'_cov'] = cov
        matrices[stage+'_r'] = c
        f,p = signal.welch(x,fs=500,axis=0,nperseg=min(len(x),2000))
        psds.append(p[f<=60])
        sd = np.sqrt(cov.diagonal())
        for j,ch in enumerate(LABELS):
            ref = np.array([k for k in range(6) if k!=j])
            link = np.median(c[j,ref])
            ratio = sd[j]/np.median(sd[ref])
            channels.append(dict(file_id=row['file_id'],stage=stage,channel=ch,sd=sd[j],link=link,ratio=ratio,
                flag=ratio>4 and link<-.8,peak=f[np.argmax(p[:,j])],
                slow=p[(f>=1)&(f<4),j].sum()/p[f<=45,j].sum(),
                line=p[(f>=59)&(f<=61),j].sum()/p[:,j].sum()))
    for start in range(0,len(x)-4999,5000):
        m,_,_ = signature(x[start:start+5000])
        windows.append(dict(file_id=row['file_id'],sec=start/500,**m))
    record['fraction'] = np.mean([w['opposed'] for w in windows]) if windows else np.nan
    np.savez_compressed(PRIVATE/'spatial'/f"{row['file_id']}.npz",freq=f[f<=60],spectra=psds,**matrices)
    return record, channels, windows


def simulate():
    rng = np.random.default_rng(SEED)
    b = rng.normal(size=(30000,8))
    a = rng.normal(size=(len(b),1))
    single = b.copy()
    single[:,0] += 35*a[:,0]
    shared = b+5*a
    cases = {'shared':shared,'one large':single,'all-8 CAR':single-single.mean(1,keepdims=True),
             'inverted shared':shared*[-1]+0.0,'unequal opposite':b+a*[-35,5,5,5,5,5,2,1],
             'signed copies':a*[-7,1,1,1,1,1,1,1]}
    cases['inverted shared'][:,1:] *= -1
    return pd.DataFrame([dict(scenario=k,**signature(x)[0]) for k,x in cases.items()])


if __name__=='__main__':
    verify()
    (PRIVATE/'spatial').mkdir(exist_ok=True)
    q = load('eeg_quality.csv').query("phase in ['pre','post'] and status=='checked'")
    by = prev('reference.csv').set_index('source_file').recording.to_dict()
    rec,chan,win = [],[],[]
    with ProcessPoolExecutor(max_workers=2) as pool:
        for i,(row,c,w) in enumerate(pool.map(process,[(r,by.get(r['source_file'],'')) for r in q.to_dict('records')])):
            rec.append(row)
            chan.extend(c)
            win.extend(w)
            if i%25==0: print(i,flush=True)
    frame = pd.DataFrame(rec)
    assert set(frame.loc[frame.linked & frame.filtered_opposed,'recording'])==set(prev('spatial_modes.csv').query('opposed').recording)
    save(frame,'spatial.csv')
    save(pd.DataFrame(chan),'channels.csv')
    save(pd.DataFrame(win),'windows.csv')
    save(simulate(),'simulations.csv',True)
