"""Fail-closed local/CI release gate. All runtime data goes to a disposable directory."""
import argparse,hashlib,json,os,shutil,subprocess,sys,tempfile,time
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'build/quality'
REPORT=OUT/'gate.json'
def fingerprint():
    paths=[]
    for folder in ('backend','frontend','resume-app','scripts','qa','packaging','.github'):
        for p in (ROOT/folder).rglob('*'):
            rel=p.relative_to(ROOT)
            if any(s in {'node_modules','__pycache__','.venv','data'} for s in rel.parts):continue
            if rel.parts[:2] in {('frontend','resume'),('packaging','assets'),('resume-app','dist')}:continue
            if p.is_file() and p.suffix in {'.py','.js','.mjs','.cjs','.ts','.vue','.css','.html','.json','.png','.svg','.woff2','.txt','.ps1','.iss','.yml','.yaml'}:paths.append(p)
    h=hashlib.sha256()
    for p in sorted(paths):h.update(p.relative_to(ROOT).as_posix().encode());h.update(p.read_bytes())
    return h.hexdigest()

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--verify-existing',action='store_true');args=parser.parse_args()
    OUT.mkdir(parents=True,exist_ok=True)
    if args.verify_existing:
        value=json.loads(REPORT.read_text(encoding='utf-8'))
        if value.get('status')!='passed' or value.get('source_sha256')!=fingerprint():raise SystemExit('Release blocked: missing/failed/stale quality gate. Run scripts/quality_gate.py again.')
        print('Quality gate matches current sources');return
    result={'status':'running','source_sha256':fingerprint(),'checks':[],'paid_model_calls':False}
    def save():REPORT.write_text(json.dumps(result,indent=2),encoding='utf-8')
    save()
    npm=shutil.which('npm.cmd' if sys.platform=='win32' else 'npm')
    node=shutil.which('node')
    if not npm or not node:raise SystemExit('Node and npm are required')
    temporary=tempfile.TemporaryDirectory(prefix='gate-',dir=ROOT/'build')
    home=Path(temporary.name).resolve();assert home.is_relative_to((ROOT/'build').resolve())
    env={**os.environ,'PM_DATA_DIR':str(home/'data'),'PM_SKILLS_DIR':str(home/'skills'),'PM_APP_HOME':str(home),'LOCALAPPDATA':str(home/'local')}
    steps=[('backend',[sys.executable,'-m','unittest','discover','-s','backend/tests']),
           ('ai-evaluation',[sys.executable,'scripts/evaluate_ai_controls.py']),
           ('team-rag',[sys.executable,'scripts/evaluate_team_rag.py','--output','build/quality/team-rag','--check']),
           ('markdown',[node,'--test','frontend/tests/markdown.test.mjs','frontend/tests/event-stream.test.mjs']),
           ('resume-output',[npm,'--prefix','resume-app','run','test:resume-output']),
           ('ai-worker',[npm,'--prefix','resume-app','run','test:ai-worker']),
           ('resume-build',[npm,'--prefix','resume-app','run','build']),
           ('visual',[sys.executable,'scripts/visual_regression.py'])]
    try:
        for name,command in steps:
            start=time.monotonic()
            print('Checking '+name,flush=True)
            with (OUT/(name+'.log')).open('w',encoding='utf-8') as log:
                completed=subprocess.run(command,cwd=ROOT,env=env,stdout=log,stderr=log,timeout=1800)
            result['checks'].append({'name':name,'passed':completed.returncode==0,'seconds':round(time.monotonic()-start,2)});save()
            if completed.returncode:raise RuntimeError(name+' failed; see build/quality/'+name+'.log')
        if result['source_sha256']!=fingerprint():raise RuntimeError('Source files changed during tests; rerun the gate')
        result['status']='passed';save();print('All quality checks passed',flush=True)
    except BaseException:
        result['status']='failed';save();raise
    finally:temporary.cleanup()

if __name__=='__main__':main()
