#!/usr/bin/env python3
"""RAD-RUBIN-001 v1.0. Standalone manual pilot. See --help."""
import os,sys,sqlite3,json,hashlib,subprocess,shlex,math,io,csv,datetime,base64,fcntl,traceback,re
from pathlib import Path
from urllib.parse import urlencode
from statistics import median
A,B,C='170666303755911200','171193975370678326','313853517411385444'
queue=[A,C,B]
generation='20261216T141614703029Z'
report_hash='ca764b5a6ce02961bb9fe52abeccb62c933070c22725b3d299123a145f166a30'
def sha(b):return hashlib.sha256(b).hexdigest()
def now():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def encode(x):return json.dumps(x,sort_keys=True,allow_nan=False,indent=2).encode()
def put(p,b):
    if p.exists() and p.read_bytes()==b:return
    t=p.with_suffix(p.suffix+'.tmp')
    with t.open('wb') as f:f.write(b);f.flush();os.fsync(f.fileno())
    t.replace(p)
def check(test,msg):
    if not test:raise ValueError(msg)
def sep(a,b):
    x,y,u,v=map(math.radians,(*a,*b))
    return math.degrees(2*math.asin(min(1,math.sqrt(math.sin((y-v)/2)**2+math.cos(y)*math.cos(v)*math.sin((x-u)/2)**2))))*3600
def optical(db):
    con=sqlite3.connect(db.resolve().as_uri()+'?mode=ro',uri=True,timeout=5)
    con.execute('pragma query_only=ON');con.execute('begin')
    out={i:[] for i in queue}
    try:
        for sid,ts,h,p in con.execute("select sid,processed,hash,payload from current where conflict=0 and (payload like ? or payload like ? or payload like ?)",tuple('%'+i+'%' for i in queue)):
            packet=json.loads(p);s=packet['diaSource'];i=str(s.get('diaObjectId'))
            if i not in out:continue
            check(str(s['diaSourceId'])==sid and sha(json.dumps(s,sort_keys=True).encode())==h,'source hash/ID disagreement '+sid)
            full=sha(p.encode())
            origins=con.execute("""select distinct o.file_sha,o.kind from origins o join versions v using(sid,processed,hash)
                join files f on f.path=o.path and f.sha256=o.file_sha where o.sid=? and o.processed=? and o.hash=? and v.payload=?""",(sid,ts,full,p)).fetchall()
            check(origins,'Missing indexed provenance for '+sid)
            reasons=[]
            if s.get('timeWithdrawnMjdTai'):reasons.append('withdrawn')
            solar=packet.get('ssSource') or {}
            if solar.get('designation') or any(str(x) not in ('None','0','-1','') for x in [s.get('ssObjectId'),solar.get('ssObjectId')]):reasons.append('solar')
            for k in ['isDipole','pixelFlags_bad','pixelFlags_nodata','pixelFlags_edge','pixelFlags_saturatedCenter','glint_trail','psfFlux_flag']:
                if s.get(k):reasons.append(k)
            try:
                ra,dec,mjd,flux,err=[float(s[k]) for k in ('ra','dec','midpointMjdTai','psfFlux','psfFluxErr')]
                check(0<=ra<360 and -90<=dec<=90 and 50000<mjd<100000 and math.isfinite(flux) and 0<err<math.inf and s.get('visit') is not None and s.get('band') in list('ugrizy'),'values')
            except (TypeError,KeyError,ValueError):reasons.append('invalid measurement')
            fields={k:str(v) if k.endswith('Id') and v is not None else v for k,v in s.items()}
            out[i].append(dict(source=fields,excluded=reasons,source_sha=h,version_sha=full,origins=origins))
    finally:con.close()
    return out
def summarize(rows):
    import numpy as np
    from astropy.time import Time
    good=[r['source'] for r in rows if not r['excluded']]
    check(len({s['visit'] for s in good})>=3,'fewer than three usable visits')
    pos=[(s['ra'],s['dec']) for s in good];anchor=pos[0][0]
    center=[(anchor+median((x-anchor+180)%360-180 for x,y in pos))%360,median(y for x,y in pos)]
    scatter=max(sep(center,p) for p in pos)
    check(scatter<=2,'position spread exceeds 2 arcsec')
    bands={}
    for s in good:
        s['UTC']=Time(s['midpointMjdTai'],format='mjd',scale='tai').utc.isot+'Z'
        bands.setdefault(s['band'],{}).setdefault(s['UTC'][:10],{}).setdefault(str(s['visit']),[]).append(s['psfFlux'])
    curves={b:{d:median(median(x) for x in v.values()) for d,v in days.items()} for b,days in bands.items()}
    check(max(map(len,curves.values()))>=3,'fewer than three valid nights in one band')
    return dict(position=center,max_offset_arcsec=scatter,visits=len({s['visit'] for s in good}),used=len(good),total=len(rows),nightly_nJy=curves,
        missing_axis_errors=sum(any(s.get(k) is None for k in ['raErr','decErr']) for s in good))
WORKER=r"""
import os,json,sys,base64,hashlib,urllib.request,urllib.parse,datetime,math,socket,sqlite3,re
from pathlib import Path
root=Path.home()/'radio-live'
assert socket.gethostname().split('.')[0]=='sable-hp','Expected sable-hp'
assert root.is_dir(),'Missing ~/radio-live'
os.umask(0o077)
dest=Path.home()/'radio-referrals'/'RAD-RUBIN-001'
dest.mkdir(parents=True,exist_ok=True)
def inventory():
    db=root/'database/radio.sqlite3'
    c=sqlite3.connect(db.resolve().as_uri()+'?mode=ro',uri=True)
    count=c.execute('select count(*) from observations').fetchone()[0];c.close()
    out=dict(observations=count,files=[],errors=[],references=[],scanned=0)
    try:import h5py
    except ImportError:h5py=None
    def hms(x):
        a,b,c=map(float,str(x).replace('h',':').replace('m',':').replace('s','').split(':'))
        return math.copysign(abs(a)+b/60+c/3600,a)
    roots=[root,Path(req['bl']).expanduser().resolve()]
    roots.extend(p for p in Path.home().iterdir() if p.is_dir() and not p.is_symlink() and re.search(r'breakthrough|^bl[-_]|^radio[-_]archive',p.name,re.I))
    for base in dict.fromkeys(roots):
        if not base.is_dir():out['errors'].append('BL directory missing');continue
        for parent,dirs,names in os.walk(base,onerror=lambda e:out['errors'].append(str(e)[:150])):
            dirs[:]=[d for d in dirs if d not in ('.git','.venv','venv','__pycache__')]
            for name in names:
                out['scanned']+=1
                if out['scanned']>60000:raise RuntimeError('inventory exceeds 60000 files; narrow BL root')
                p=Path(parent)/name
                if p.is_symlink():continue
                try:
                    ext=p.suffix.lower()
                    if ext in ('.csv','.json','.md','.txt') and out['scanned']<=3000 and p.stat().st_size<=500000 and len(out['references'])<60:
                        data=p.read_bytes()
                        for i in req['ids']:
                            if i.encode() in data:out['references'].append([i,name,hashlib.sha256(data).hexdigest()])
                    if ext not in ('.h5','.hdf5','.fits','.fit') and not re.fullmatch('[a-fA-F0-9]{64}',name):continue
                    with p.open('rb') as f:header=f.read(28800)
                    if header.startswith(b'\x89HDF'):
                        if not h5py:raise RuntimeError('Use Pavilion Python with h5py')
                        with h5py.File(p,'r') as f:
                            if 'data' not in f:continue
                            d=f['data'];a=d.attrs
                            if 'src_raj' not in a:continue
                            ra=float(a['src_raj'])*15;dec=float(a['src_dej'])
                            freq=float(a['fch1']);df=float(a['foff']);n=d.shape[-1]
                            obj=str(a['source_name']);epoch=float(a['tstart'])
                            if not (0<freq<120000 and 0<freq+df*(n-1)<120000 and df and n>1 and 40000<epoch<100000):continue
                            row=dict(instrument='GBT candidate',object=obj,fch1_MHz=freq,foff_MHz=df,nchans=n,mjd_native=epoch,
                                radius_arcsec=0.5*1.02*299.792458/max(freq,freq+df*(n-1))/100*206265)
                    elif header.startswith(b'SIMPLE'):
                        a={}
                        for j in range(0,len(header),80):
                            line=header[j:j+80].decode('ascii','ignore')
                            if line[:8].strip()=='END':break
                            if line[8:10]=='= ':a[line[:8].strip()]=line[10:].split('/')[0].strip().strip("'").strip()
                        if 'APF' not in str(a).upper() and 'LEVY' not in str(a).upper() and 'HIP' not in a.get('OBJECT','').upper():continue
                        ra=hms(a['RA'])*15;dec=hms(a['DEC'])
                        row=dict(instrument='APF candidate',object=a['OBJECT'],epoch=a['DATE-OBS'],radius_arcsec=1.0)
                    else:continue
                    if not (0<=ra<360 and -90<=dec<=90):raise ValueError('coordinate convention')
                    row.update(file=name,position=[ra,dec],bytes=p.stat().st_size)
                    if row not in out['files']:out['files'].append(row)
                except Exception as e:
                    if len(out['errors'])<15:out['errors'].append(name+': '+str(e)[:120])
    return out
def fetch():
    url=req['url'];allowed=('almascience.nrao.edu','almascience.eso.org','gea.esac.esa.int','gaia.ari.uni-heidelberg.de','skyview.gsfc.nasa.gov')
    def safe(u):
        a=urllib.parse.urlsplit(u)
        if a.scheme!='https' or a.hostname not in allowed:raise ValueError('Disallowed provider')
    class Guard(urllib.request.HTTPRedirectHandler):
        def redirect_request(self,r,fp,code,msg,headers,newurl):
            safe(newurl);return super().redirect_request(r,fp,code,msg,headers,newurl)
    safe(url)
    with urllib.request.build_opener(Guard()).open(url,timeout=35) as f:
        b=f.read(4194305)
        if not b or len(b)>4194304:raise ValueError('empty or >4 MiB')
    h=hashlib.sha256(b).hexdigest();p=dest/h
    if not p.exists():
        t=dest/(h+'.'+str(os.getpid()));t.write_bytes(b);t.replace(p)
    if hashlib.sha256(p.read_bytes()).hexdigest()!=h:raise ValueError('Pavilion hash mismatch')
    return dict(url=url,utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),sha256=h,body=base64.b64encode(b).decode())
print(json.dumps(inventory() if req['op']=='inventory' else fetch(),allow_nan=False))
"""
def remote(req):
    py=os.getenv('RAD_PYTHON','python3')
    check(re.fullmatch(r'[A-Za-z0-9_./+-]+',py) and not py.startswith('-'),'Use absolute RAD_PYTHON path')
    p=subprocess.run(['ssh','-T','-o','BatchMode=yes','-o','ConnectTimeout=10','sable-hp-lan',py,'-'],
        input=('req='+repr(req)+'\n'+WORKER).encode(),capture_output=True,timeout=100)
    check(not p.returncode,p.stderr.decode(errors='replace')[-600:] or 'SSH returned '+str(p.returncode))
    return json.loads(p.stdout)
def table(b):
    reader=csv.DictReader(io.StringIO(b.decode('utf-8-sig')))
    check(reader.fieldnames and len(reader.fieldnames)>1,'Expected TAP CSV, check query and endpoint')
    return [{k.lower():v for k,v in row.items()} for row in reader]
def image(b,pos):
    import numpy as np
    from astropy.io import fits
    from astropy.wcs import WCS
    from astropy.coordinates import SkyCoord
    with fits.open(io.BytesIO(b),memmap=False) as hd:
        hd.verify('exception');h=hd[0].header
        check(h.get('NAXIS')==2 and 0<h['NAXIS1']<=512 and 0<h['NAXIS2']<=512,'Unexpected plane')
        w=WCS(h).celestial
        arr=hd[0].data.astype(float)
        x,y=map(lambda z:int(round(float(z))),w.world_to_pixel(SkyCoord(*pos,unit='deg')))
        ny,nx=arr.shape
        check(30<=x<nx-30 and 30<=y<ny-30 and np.isfinite(arr[y,x]),'No usable centre')
        yy,xx=np.indices(arr.shape);d=np.hypot(xx-x,yy-y)
        bg=arr[(d>12)&(d<30)&np.isfinite(arr)]
        check(bg.size>1800,'Insufficient background')
        med=float(np.median(bg));noise=float(1.4826*np.median(abs(bg-med)))
        check(noise>0 and math.isfinite(noise),'No usable local scatter')
        return dict(pixel=[x,y],shape=list(arr.shape),value=float(arr[y,x]),background=med,robust_scatter=noise,
            contrast_in_scatter_units=(float(arr[y,x])-med)/noise,unit=h.get('BUNIT') or 'unspecified native units',
            beam_deg=[h.get('BMAJ'),h.get('BMIN')],epoch=h.get('DATE-OBS'),valid_background_pixels=int(bg.size))
def choose(summary,inv):
    hits={i:[] for i in summary}
    for r in inv['files']:
        for i,s in summary.items():
            distance=sep(s['position'],r['position'])
            if distance<=r['radius_arcsec'] and 'OFF' not in r['object'].upper():
                hits[i].append(dict(file=r['file'],offset_arcsec=distance,instrument=r['instrument']))
    return max(summary,key=lambda i:(bool(hits[i]),-queue.index(i))),hits
def tap(base,sql):
    return base+'?'+urlencode(dict(REQUEST='doQuery',LANG='ADQL',FORMAT='csv',QUERY=sql))
def main():
    import argparse
    parser=argparse.ArgumentParser(description='Run on pots. Repeat identical command to retry. New --out for fresh observations.')
    parser.add_argument('--out',type=Path,default=Path.home()/'RAD-RUBIN-001')
    parser.add_argument('--db',type=Path,default=Path.home()/'rubin-live/cumulative/measurements.sqlite3')
    parser.add_argument('--bl',default='~/radio-live',help='Additional Pavilion Breakthrough Listen directory')
    args=parser.parse_args()
    os.umask(0o077);root=args.out.resolve();root.mkdir(mode=0o700,parents=True,exist_ok=True)
    lock=(root/'.lock').open('a')
    try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    except BlockingIOError:sys.exit('Already running. Wait for the active run.')
    cache=root/'cache';cache.mkdir(exist_ok=True)
    report=root/'REPORT.md';retry=shlex.join([sys.executable,str(Path(__file__).resolve()),*sys.argv[1:]])
    stages=['Pavilion inventory','Rubin provenance and astrometry','Target selection and archive metadata','Continuum image','Evidence package','Adapter replay']
    state=['PENDING']*6;notes=[];issues=[];files={};records=[];adapters=[];step=0
    def render(status):
        lines=['# RAD-RUBIN-001  |  '+status,'Updated '+now(),'Referral generation '+generation,
            'Live optical snapshot may differ from the original publication.','',
            *[f'{k+1}. {a} — {b}' for k,(a,b) in enumerate(zip(stages,state))],'',*notes,
            '','## Recovery and limitations',*(issues or ['No execution issue recorded.']),
            '','Repeat to retry failed requests. Valid responses and optical snapshot are reused.',
            'Use a new --out directory for a fresh snapshot or suspected cache corruption.','', '    '+retry,
            '','No physical association, calibrated upper limit, transient coincidence or technosignature is established by this test.']
        put(report,('\n'.join(lines)+'\n').encode())
    def save(name,b):
        put(root/name,b);files[name]=dict(bytes=len(b),sha256=sha(b))
    def request(label,url,parse):
        key=sha(url.encode());p=cache/key
        if p.exists():
            rec=json.loads(p.read_bytes())
            check('body' in rec and 'sha256' in rec,'Corrupt cache. Use a fresh --out.')
        else:
            rec=remote(dict(op='fetch',url=url))
        b=base64.b64decode(rec['body'],validate=True)
        check(rec['url']==url and sha(b)==rec['sha256'],'Cache integrity failed. Use a fresh --out.')
        result=parse(b)
        if not p.exists():put(p,encode(rec))
        save(label,b);records.append({k:v for k,v in rec.items() if k!='body'}|dict(file=label))
        adapters.append((label,parse,encode(result)))
        return result
    def advance(n):
        nonlocal step
        step=n;print(str(n+1),stages[n],flush=True);render('RUNNING')
    try:
        advance(0)
        inv=remote(dict(op='inventory',ids=queue,bl=args.bl))
        save('pavilion.json',encode(inv))
        g=sum(r['instrument'].startswith('GBT') for r in inv['files']);a=len(inv['files'])-g
        notes.append(f"\nPavilion has {inv['observations']} observation rows and {len(inv['references'])} candidate text references. Parsed {g} filterbank and {a} optical headers.")
        if inv['errors'] or g<10 or a<8:
            issues.append('Incomplete Listen screen. Set RAD_PYTHON to the absolute Pavilion Python with h5py and use --bl /absolute/archive/path. Check pavilion.json. '+str(inv['errors'][:2]))
        state[0]='PARTIAL' if issues else 'PASS'
        advance(1)
        import astropy,numpy
        from astropy.utils import iers
        iers.conf.auto_download=False
        snap=cache/'snapshot.json'
        if snap.exists():
            obj=json.loads(snap.read_bytes());rows=obj['rows']
            check(sha(encode(rows))==obj['hash'] and obj['db']==str(args.db.resolve()),'Snapshot mismatch. Use a fresh --out.')
        else:
            rows=optical(args.db)
            check(any(rows.values()),'No referrals found in current table')
            obj=dict(rows=rows,hash=sha(encode(rows)),db=str(args.db.resolve()),utc=now())
            put(snap,encode(obj))
        summary={}
        notes+=['','## Optical measurements','Snapshot '+obj['utc']+'. Positions use median Rubin RA/Dec in degrees, treated as ICRS. Offsets describe observed scatter. Native errors remain in optical.json.','']
        for i in queue:
            try:summary[i]=summarize(rows[i])
            except ValueError as e:
                issues.append(i+' excluded: '+str(e)+'. Check current rows, flags and timestamps. Use new --out for updated data.');continue
            s=summary[i];x,y=s['position']
            curves=', '.join(f'{k} {len(v)} nights, range {max(v.values())-min(v.values()):.2f} nJy' for k,v in s['nightly_nJy'].items())
            notes.append(f"- {i} at {x:.8f}, {y:+.8f}. {s['used']}/{s['total']} rows, {s['visits']} visits, max offset {s['max_offset_arcsec']:.3f} arcsec. {curves}. Missing axis errors on {s['missing_axis_errors']} rows.")
        check(summary,'No usable optical targets. Check optical quality and schema.')
        save('optical.json',encode(rows));state[1]='PASS' if len(summary)==3 else 'PARTIAL'
        advance(2)
        target,hits=choose(summary,inv);pos=summary[target]['position'];x,y=pos
        notes+=['','## Selected '+target, 'Local Listen pointing leads by target: '+json.dumps(hits),
            'Local GBT half-power radius estimated at highest channel for a 100 m dish. APF uses a 1 arcsec screening radius. Header matches require pointing, epoch, calibration and source checks. Public Listen archive outside local holdings was not screened.',
            'Priority goes to a local pointing lead, then previous ALMA metadata, recent two-band activity, then the existing g-band referral.']
        save('selection.json',encode(dict(target=target,hits=hits,summary=summary)))
        al="SELECT TOP 20 obs_id,member_ous_uid,proposal_id,band_list,s_ra,s_dec,t_min,t_max,s_resolution,cont_sensitivity_bandwidth,frequency_support,access_url FROM ivoa.obscore WHERE 1=CONTAINS(POINT('ICRS',%s,%s),s_region)"%(x,y)
        ga="SELECT TOP 30 source_id,ra,dec,ref_epoch,ra_error,dec_error,parallax,parallax_error,pmra,pmdec FROM gaiadr3.gaia_source WHERE 1=CONTAINS(POINT('ICRS',ra,dec),CIRCLE('ICRS',%s,%s,0.00277777778))"%(x,y)
        success=0
        for label,sql,hosts in [('ALMA',al,['https://almascience.nrao.edu/tap/sync','https://almascience.eso.org/tap/sync']),('Gaia',ga,['https://gea.esac.esa.int/tap-server/tap/sync','https://gaia.ari.uni-heidelberg.de/tap/sync'])]:
            errors=[]
            for host in hosts:
                try:
                    data=request(label+'.csv',tap(host,sql),table)
                    if label=='Gaia':
                        data.sort(key=lambda r:sep(pos,(float(r['ra']),float(r['dec']))))
                        if data:
                            r=data[0];off=sep(pos,(float(r['ra']),float(r['dec'])))
                            notes.append(f"Gaia DR3 nearest of {len(data)} returned: {r['source_id']}, {off:.4f} arcsec at catalog coordinates. Parallax {r['parallax']} ± {r['parallax_error']} mas. Epoch {r['ref_epoch']}. Proper motion and blending require review.")
                        else:notes.append('Gaia returned zero rows within 10 arcsec.')
                    else:
                        notes.append(f"ALMA footprint query returned {len(data)} rows, capped at 20. Projects and bands: "+str(sorted(set((r['proposal_id'],r['band_list']) for r in data)))+'. Footprint metadata alone gives no local sensitivity.')
                    success+=1;break
                except Exception as e:errors.append(str(e)[:220])
            else:issues.append(label+' failed. Verify Pavilion HTTPS, TAP schema and availability, then retry. '+str(errors))
        state[2]='PASS' if success==2 else 'PARTIAL'
        advance(3)
        survey='NVSS' if y>-39.9 else 'SUMSS'
        def sky(coord):
            return 'https://skyview.gsfc.nasa.gov/cgi-bin/images?'+urlencode(dict(Position='%s,%s'%tuple(coord),Survey=survey,Coordinates='J2000',Pixels=120,Size=0.5,Return='FITS',Sampler='NN'))
        ctrl=[187.277915,2.052388] if survey=='NVSS' else [294.85429,-63.71267]
        ctrlname='3C 273' if survey=='NVSS' else 'PKS 1934-638'
        def control(b):return image(b,ctrl)
        control_ok=False
        try:
            cv=request(survey+'-control.fits',sky(ctrl),control)
            contrast=cv['contrast_in_scatter_units']
            notes.append(f'Image control {ctrlname} has central contrast {contrast:.2f} local scatter units.')
            check(contrast>=5,'control below 5 local scatter units')
            control_ok=True
        except Exception as e:
            issues.append('Check control WCS, survey response and beam before interpreting target. '+str(e)[:200])
        def read_image(b):return image(b,pos)
        result=request(survey+'.fits',sky(pos),read_image)
        save('measurement.json',encode(result))
        if not control_ok: notes.append('Control incomplete. Treat pixel values as unvalidated diagnostics only.')
        notes+=['','## '+survey+' archival continuum at '+('1.4 GHz' if survey=='NVSS' else '843 MHz'),
            'SkyView nearest pixel and annulus from 12 to 30 pixels. Median background and 1.4826 × MAD are descriptive. Pixels are correlated. No simultaneous coverage assumed.',
            '','    '+json.dumps(result),'','Inspect the beam, nearby sources, native image and local calibration before attribution.']
        state[3]='PASS' if control_ok else 'PARTIAL'
        advance(4)
        save('requests.json',encode(records))
        save('runner.py',Path(__file__).read_bytes())
        manifest=dict(schema='RAD-RUBIN-pilot/1',target=target,generation=generation,referral_report_sha256=report_hash,
            snapshot_utc=obj['utc'],created=now(),files=files,python=sys.version,astropy=astropy.__version__,numpy=numpy.__version__,
            status='archival screening only',limitations=issues)
        put(root/'manifest.json',encode(manifest))
        for name,rec in json.loads((root/'manifest.json').read_bytes())['files'].items():
            check(sha((root/name).read_bytes())==rec['sha256'],'Evidence mismatch '+name)
        notes.append('Evidence manifest SHA-256 '+sha((root/'manifest.json').read_bytes()))
        state[4]='PASS';advance(5)
        for label,parse,expected in adapters:
            check(encode(parse((root/label).read_bytes()))==expected,'Non-repeatable parser '+label)
        notes.append('Replayed from original bytes: '+', '.join(a[0] for a in adapters)+'. Manual pilot only. Production ingestion and scheduling remain outside this run.')
        state[5]='PASS'
        render('PARTIAL' if issues else 'COMPLETE')
        if issues:print('\aReview recovery notes in '+str(report),file=sys.stderr)
        print(report.read_text());print('Report:',report);return 2 if issues else 0
    except (Exception,KeyboardInterrupt) as e:
        state[step]='STOPPED'
        fixes=['Run ssh sable-hp-lan hostname from pots. Verify the host key, login, SSH agent, Python and ~/radio-live/database/radio.sqlite3.',
        'Use the Rubin Python with numpy and astropy. Check the research mount and --db path. Preserve the canonical database. Check source hashes against the selected versions.',
        'Check the coordinates, response schema and network from sable-hp.',
        'Check SkyView service access and survey coverage. For invalid or missing pixels inspect the footprint before retrying.',
        'Check free space, write access and file hashes. Preserve the old directory and use a new --out if corrupt.',
        'Compare adapter versions and the archived inputs. Keep the failed evidence.'][step]
        issues.append(type(e).__name__+' '+str(e)[:700]+'\n\n'+fixes)
        render('STOPPED');print('\a'+report.read_text(),file=sys.stderr);return 1
if __name__=='__main__':sys.exit(main())
