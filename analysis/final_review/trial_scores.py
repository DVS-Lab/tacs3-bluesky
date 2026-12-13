"""Replay exact accepted events. Vary only one integration window at a time."""
from context import *
from spectra import pair, core, config
from concurrent.futures import ProcessPoolExecutor


def compute(item):
    job, rows = item
    raw,t,fs,names,_,_ = pair(job)
    _,y,roi,refs,_ = core.preprocess(raw,fs,names,config['preprocessing'])
    a = y[:,roi] - y[:,refs].mean(1,keepdims=True)
    results = []
    for row in rows:
        event = row['event']
        spec = dict(config['estimands'][event])
        spec['grid_hz'] = [*spec['band_hz'],spec['grid_hz'][-1]]
        log = pd.read_csv(OUT/'events'/f"{job['id']}_{event}.csv",float_precision='round_trip')
        stamp = log.loc[log.retained,'event_sec'].to_numpy()
        ix = np.minimum(np.searchsorted(t,stamp),len(t)-1)
        ix -= ((ix>0)&(abs(t[ix-1]-stamp)<abs(t[ix]-stamp))).astype(int)
        start,end = spec['epoch_sec']
        times = np.arange(round((end-start)*fs))/fs+start
        pos = ix[:,None]+round(start*fs)+np.arange(len(times))[None,:]
        assert pos.min()>=0 and pos.max()<len(y) and abs(t[ix]-stamp).max()<=.01
        epochs = a[pos].transpose(0,2,1)
        theta = event.startswith('feedback')
        frame = pd.DataFrame(dict(recording=job['id'],event=event,source_row=log.index[log.retained]))
        for label,kw in [('replay',{}),('alt_base',dict(baseline_sec=[-.9,-.4] if theta else [-1.1,-.6])),
                         ('narrow',dict(analysis_sec=[.3,.6] if theta else [-.3,0]))]:
            frame[label] = core.spectra(epochs,times,fs,{**spec, **kw})[1].mean(1)
        assert len(frame)==row['n_retained'] and abs(frame.replay.mean()-row['replay'])<1e-6
        results.append(frame)
    return pd.concat(results)


if __name__ == '__main__':
    verify()
    jobs = {r['id']:r for r in json.loads((OUT/'jobs.json').read_text())['jobs']}
    items = [(jobs[k],g.to_dict('records')) for k,g in prev('band_sensitivity.csv').groupby('recording')]
    with ProcessPoolExecutor(max_workers=2) as pool:
        frames = []
        for i,frame in enumerate(pool.map(compute,items)):
            frames.append(frame)
            if i%10==0: print(i,flush=True)
    save(pd.concat(frames),'trial_scores.csv')
