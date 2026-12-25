"""Download the official DEL_4 file once, or use an existing local copy. No third-party packages required."""
import sys,subprocess,urllib.request,urllib.error,shutil,argparse
from pathlib import Path
URL='https://zenodo.org/records/17948345/files/DEL_4.csv?download=1'
def fetch(path):
    if path.exists():return
    path.parent.mkdir(exist_ok=True,parents=True)
    tmp=path.with_suffix('.csv.part')
    if tmp.exists():raise SystemExit("A partial file already exists. Use --file with a complete CSV.")
    try:
        with urllib.request.urlopen(URL,timeout=90) as response,tmp.open('xb') as f:
            shutil.copyfileobj(response,f)
        with tmp.open(encoding='utf-8-sig') as f:head=f.readline().lower()
        if not all(k in head for k in ['time','track','type']) or tmp.stat().st_size<500000:
            raise ValueError('Unexpected response. The expected DEL_4 data was not received.')
        tmp.rename(path)
    except (OSError,ValueError,urllib.error.URLError) as e:
        raise SystemExit(f'Download not completed ({e}). Obtain DEL_4.csv from the official Zenodo record 17948345 and pass --file to use it locally.') from e
    finally:
        if tmp.exists():tmp.unlink()
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--file',type=Path);p.add_argument('--out',default='del4_run')
    p.add_argument('--bounds',nargs=4);p.add_argument('--threshold',default='.60')
    a=p.parse_args()
    path=a.file or Path('data/DEL_4.csv')
    if not a.file:fetch(path)
    if not path.is_file():p.error('Local file missing')
    subprocess.run([sys.executable,str(Path(__file__).with_name('trajectory.py')),str(path),'--source',
      'DEL_4 input • verify origin against Ali et al., Zenodo 17948345 • hazard labels unavailable',
      '--out',a.out,'--threshold',a.threshold]+(['--bounds',*a.bounds] if a.bounds else []),check=True)
