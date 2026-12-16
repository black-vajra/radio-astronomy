from rad_rubin import *
import rad_rubin as rr,tempfile,numpy as np,h5py,socket,contextlib
from astropy.io import fits
from astropy.wcs import WCS
from unittest.mock import patch
root=Path(tempfile.mkdtemp());db=root/'test.db';out=root/'run'
s=sqlite3.connect(db)
s.executescript('create table current(sid text,processed real,hash text,payload text,conflict int);create table versions(sid text,processed real,hash text,payload text);create table origins(sid text,processed real,hash text,path text,file_sha text,kind text);create table files(path text,sha256 text);insert into files values("path","xx");')
for k,i in enumerate(queue):
 for j in range(3):
    sid=str(100*k+j);src=dict(diaObjectId=int(i),diaSourceId=int(sid),midpointMjdTai=61350+j,visit=j,band='i',ra=30.+k,dec=-5.,psfFlux=200*j,psfFluxErr=10,raErr=.00002,decErr=.00001)
    p=json.dumps(dict(diaSource=src));h=sha(p.encode())
    s.execute('insert into current values(?,?,?,?,0)',(sid,1,sha(json.dumps(src,sort_keys=True).encode()),p))
    s.execute('insert into versions values(?,?,?,?)',(sid,1,h,p));s.execute('insert into origins values(?,?,?,"path","xx","archive")',(sid,1,h))
s.commit()
home=root/'radio-live';(home/'database').mkdir(parents=True)
sqlite3.connect(home/'database/radio.sqlite3').execute('create table observations(id)')
for i in range(10):
 with h5py.File(home/f'{i}.h5','w') as f:
    d=f.create_dataset('data',(2,1,10));d.attrs.update(dict(src_raj=31./15,src_dej=-5.,fch1=1450.,foff=-.1,source_name='Test',tstart=60000))
for i in range(8):
 h=fits.PrimaryHDU();h.header.update({'OBJECT':'HIP test','RA':'02:30:00','DEC':'-05:00:00','DATE-OBS':'2020-01-03'});h.writeto(home/f'{i}.fits')
buf=io.StringIO()
with patch.object(socket,'gethostname',return_value='sable-hp'),patch.object(Path,'home',return_value=root),contextlib.redirect_stdout(buf):
 exec(WORKER,{'req':dict(op='inventory',ids=queue,bl=str(home))})
inv=json.loads(buf.getvalue());assert len(inv['files'])==18,inv
calls=[];fail=True
def fake(req):
 if req['op']=='inventory':return inv
 u=req['url'];calls.append(u)
 if 'skyview' in u:
    if fail and '187.277' not in u:raise RuntimeError('simulated outage')
    w=WCS(naxis=2);w.wcs.crval=[187.277915,2.052388] if '187.277' in u else [31,-5];w.wcs.crpix=[60,60];w.wcs.cdelt=[-.004,.004];w.wcs.ctype=['RA---TAN','DEC--TAN']
    buf=io.BytesIO();arr=np.random.default_rng(42).normal(size=(120,120));arr[59,59]=100;fits.PrimaryHDU(arr,w.to_header()).writeto(buf);b=buf.getvalue()
 elif 'alma' in u:b=b'proposal_id,band_list\nabc,7\n'
 else:b=b'source_id,ra,dec,parallax,parallax_error,ref_epoch\n999,31,-5,1,0.2,2016\n'
 return dict(body=base64.b64encode(b).decode(),url=u,sha256=sha(b),utc=now())
rr.remote=fake
sys.argv=['rad_rubin.py','--db',str(db),'--out',str(out)]
assert main()==1 and 'simulated outage' in (out/'REPORT.md').read_text()
fail=False;calls.clear()
assert main()==0 and len(calls)==1
assert json.loads((out/'manifest.json').read_bytes())['target']==C
calls.clear();assert main()==0 and not calls
assert choose({A:{'position':[30,-5]},B:{'position':[20,-5]}},inv)[0]==A
for p in (out/'cache').iterdir():
 if 'snapshot' not in p.name and 'skyview' in p.read_text():p.write_text('{}')
assert main()==1
print('PASS')
