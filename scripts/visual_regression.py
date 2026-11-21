"""Real pages, synthetic API fixtures, reviewed PNG baselines and layout invariants."""
import argparse,base64,io,json,os,re,shutil,socket,subprocess,sys,tempfile,time,urllib.request,uuid,zipfile
from pathlib import Path
from PIL import Image
from visual_metrics import difference
from browser_navigation import navigate

ROOT=Path(__file__).resolve().parents[1]
BASELINES=ROOT/'qa/visual-baselines'
OUT=ROOT/'build/quality/visual'
MODULES={'chat':'#view-chat','library':'#view-library','stats':'#view-stats','skills':'#view-skills','ppt':'#view-ppt'}
parser=argparse.ArgumentParser();parser.add_argument('--update',action='store_true');parser.add_argument('--inject-stats-regression',action='store_true');parser.add_argument('--module',choices=MODULES);args=parser.parse_args()
if args.update and args.inject_stats_regression:parser.error('Cannot bless an injected regression')
if sys.platform!='win32':raise SystemExit('Reviewed visual baselines require Windows; use the Windows CI job.')
OUT.mkdir(parents=True,exist_ok=True)
binary=os.environ.get('PM_AGENT_BROWSER') or str(ROOT/'qa/node_modules/agent-browser/bin/agent-browser-win32-x64.exe')
chrome=os.environ.get('PM_TEST_CHROME') or r'C:\Program Files\Google\Chrome\Application\chrome.exe'
if not Path(binary).exists() or not Path(chrome).exists():raise SystemExit('Install qa npm dependencies and Chrome, or set PM_AGENT_BROWSER / PM_TEST_CHROME')
session='pm-visual-'+uuid.uuid4().hex[:10]
prefix=[binary,'--session',session,'--executable-path',chrome,'--json']
checks=[]
navigation_checks=[]
def run(*cmd):
    with (OUT/'cli-out.json').open('w',encoding='utf-8') as out,(OUT/'cli-err.txt').open('w',encoding='utf-8') as err:
        subprocess.run([*prefix,*cmd],stdout=out,stderr=err,timeout=45)
    data=json.loads((OUT/'cli-out.json').read_text(encoding='utf-8'))
    if not data['success']:raise RuntimeError(data.get('error'))
    return data['data']
def js(code):return run('eval',code).get('result')

def open_app():
    navigation_checks.append(navigate(run,host))
    (OUT/'navigation.json').write_text(json.dumps(navigation_checks,indent=2),encoding='utf-8')
def check(name,value):
    checks.append({'name':name,'passed':bool(value)})
    (OUT/'results.json').write_text(json.dumps(checks,indent=2),encoding='utf-8')
    if not value:raise AssertionError(name)

with socket.socket() as sock:sock.bind(('127.0.0.1',0));port=sock.getsockname()[1]
host=f'http://127.0.0.1:{port}'
temporary=tempfile.TemporaryDirectory(prefix='visual-',dir=ROOT/'build')
home=Path(temporary.name).resolve();assert home.is_relative_to((ROOT/'build').resolve())
env={**os.environ,'PM_DATA_DIR':str(home/'data'),'PM_SKILLS_DIR':str(home/'skills'),'PM_APP_HOME':str(home)}
log=(OUT/'server.log').open('w',encoding='utf-8')
server=subprocess.Popen([sys.executable,str(ROOT/'scripts/qa_server.py'),'--port',str(port)],cwd=ROOT,env=env,stdout=log,stderr=log,creationflags=subprocess.CREATE_NO_WINDOW)
try:
    deadline=time.monotonic()+30
    while True:
        try:urllib.request.urlopen(host+'/health',timeout=1);break
        except Exception:
            if time.monotonic()>deadline or server.poll() is not None:raise RuntimeError('Isolated QA host failed; see server.log')
            time.sleep(.1)
    for module in ([args.module] if args.module else MODULES):
        for state in ('empty','long','loading','error'):
            urllib.request.urlopen(urllib.request.Request(host+'/qa/state',data=json.dumps({'state':state}).encode(),headers={'Content-Type':'application/json'})).close()
            for width,height in ((1440,960),(390,844)):
                name=f'{module}-{state}-{width}'
                run('set','viewport',str(width),str(height))
                open_app()
                run('wait','--fn','!!window.pmAccount && !document.body.classList.contains("account-locked")')
                run('click',f'[data-view="{module}"]')
                # Disable animation and hide time/SSE noise; preserve actual page styles/layout.
                js('(()=>{const s=document.createElement("style");s.textContent="*,*::before,*::after{animation:none!important;transition:none!important;caret-color:transparent!important}.analog-clock,.event-list,.toast-root,#clock-time,#clock-date,canvas{visibility:hidden!important}";document.head.append(s);document.activeElement?.blur();return true})()')
                if state not in ('loading',):
                    condition={'stats':'!document.querySelector("#stats-cards").textContent.includes("统计加载中")','library':'!!document.querySelector("#lib-body").textContent.trim()','skills':'!!document.querySelector("#view-skills .view-load-status")&&(document.querySelector("#view-skills .view-load-status").hidden||document.querySelector("#view-skills .view-load-status button").hidden===false)','ppt':'!!document.querySelector("#ppt-scenario").options.length','chat':'document.querySelector("#chat-agent-mode")?.disabled===true'}[module]
                    # Chat's checked/disabled toggle is initialized even on an API error.
                    if module=='chat' and state=='long':condition='!document.querySelector("#chat-agent-task").hidden'
                    if module=='chat' and state=='error':condition='document.querySelector("#chat-agent-unavailable")?.hidden===false'
                    if module=='library':condition='!!document.querySelector("#lib-body").textContent.trim()&&!document.querySelector("#lib-body .lib-loading:not(.err)")'
                    if module in ('skills','ppt') and state=='error':condition=f'document.querySelector("#view-{module} .view-load-status")?.hidden===false&&document.querySelector("#view-{module} .view-load-status button")?.hidden===false'
                    run('wait','--fn',condition)
                if args.inject_stats_regression and module=='stats':
                    js('(()=>{const s=document.createElement("style");s.textContent=".stats-chart-card svg{width:100%;height:auto;display:block}";document.head.append(s);return true})()')
                    run('screenshot',str(OUT/'injected-stats-regression.png'))
                check(name+' no page overflow',js('document.documentElement.scrollWidth<=innerWidth+1'))
                if module=='stats':check(name+' small heading icons',js('[...document.querySelectorAll(".stats-chart-card h4 svg")].every(e=>e.getBoundingClientRect().height<=24)'))
                if module=='stats' and state=='error':check(name+' error is not zero data',js('document.querySelector("#stats-cards").textContent.includes("加载失败")'))
                if module in ('skills','ppt') and state=='error':check(name+' retry remains available',js(f'document.querySelector("#view-{module} .view-load-status button")?.hidden===false'))
                if module=='chat' and state=='long':check(name+' process collapsed',js('document.querySelector("[data-agent-process]")?.getAttribute("aria-expanded")==="false"'))
                screenshot=OUT/(name+'.png')
                run('screenshot',str(screenshot))
                baseline=BASELINES/(name+'.png')
                if args.update:
                    BASELINES.mkdir(parents=True,exist_ok=True);shutil.copy2(screenshot,baseline)
                else:
                    check(name+' baseline exists',baseline.exists())
                    before=Image.open(baseline).convert('RGB');after=Image.open(screenshot).convert('RGB')
                    check(name+' same image dimensions',before.size==after.size)
                    ratio,delta=difference(before,after)
                    delta.save(OUT/(name+'-diff.png'))
                    check(name+f' pixel difference {ratio:.4%}',ratio<=.025)
                print(name,flush=True)
    if args.update:
        (BASELINES/'environment.json').write_text(json.dumps({'platform':sys.platform,'browser':js('navigator.userAgent'),'viewports':[[1440,960],[390,844]],'states':['empty','long','loading','error'],'max_pixel_difference_ratio':.025,'pixel_threshold':35,'edge_tolerance_pixels':2,'review_required':True},indent=2),encoding='utf-8')
    urllib.request.urlopen(urllib.request.Request(host+'/qa/state',data=b'{"state":"empty"}',headers={'Content-Type':'application/json'})).close()
    run('set','viewport','1440','960');open_app()
    run('wait','--fn','!!window.pmAccount && !document.body.classList.contains("account-locked")')
    run('click','[data-view="settings"]');run('click','[data-sblock="api"]')
    run('wait','--fn','document.querySelector("[name=ai_max_requests]").value==="80"')
    run('fill','[name="ai_max_requests"]','7')
    run('fill','[name="ai_max_tokens"]','12000')
    run('fill','[name="ai_input_price"]','2')
    run('fill','[name="ai_output_price"]','8')
    run('click','#settings-form button[type="submit"]')
    run('wait','--fn','(async()=>{const r=await fetch("/api/settings");return (await r.json()).ai_controls?.max_requests===7})()')
    check('AI controls saved through actual settings form',js('(async()=>{const r=await fetch("/api/settings");const d=await r.json();return d.ai_controls.max_tokens===12000&&d.ai_controls.input_price===2&&d.ai_controls.output_price===8})()'))
    check('AI controls settings has no horizontal overflow',js('document.documentElement.scrollWidth<=innerWidth+1'))
    js('document.querySelector("[name=ai_max_requests]").scrollIntoView({block:"center"});true')
    run('screenshot',str(OUT/'ai-controls-settings.png'))
    run('click','[data-sblock="diagnostics"]')
    run('click','#ai-usage-refresh')
    run('wait','--fn','document.querySelector("#ai-usage-summary").textContent.includes("当前账号累计")')
    check('AI usage summary explicitly labels estimates',js('document.querySelector("#ai-usage-summary").textContent.includes("不是账单")||document.querySelector("#ai-usage-summary").textContent.includes("非服务商账单")'))
    js('window.__exports=0;window.__zip="";window.__nativeDiagnosticFetch=window.fetch;window.fetch=async(...args)=>{const r=await window.__nativeDiagnosticFetch(...args);if(String(args[0]).includes("/api/diagnostics/export")){window.__exports++;const b=new Uint8Array(await r.clone().arrayBuffer());window.__zip=btoa(String.fromCharCode(...b))}return r};fetch("/api/system/info?private=synthetic-private-query");true')
    check('diagnostic export requires explicit click',js('window.__exports===0'))
    run('click','#diagnostics-refresh')
    run('wait','--fn','document.querySelector("#diagnostics-summary").textContent.includes("当前版本")')
    run('click','#diagnostics-export');run('wait','--fn','window.__zip.length>0')
    check('diagnostic export requested once',js('window.__exports===1'))
    data=base64.b64decode(js('window.__zip'))
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        text=archive.read('diagnostics.json').decode()
        check('downloaded diagnostic excludes private query', 'synthetic-private-query' not in text)
        check('downloaded diagnostic contains scoped metadata',json.loads(text)['scope']=='current_account')
    (OUT/'diagnostics.zip').write_bytes(data)
    run('screenshot',str(OUT/'diagnostics-ui.png'))
    urllib.request.urlopen(urllib.request.Request(host+'/qa/state',data=b'{"state":"recoverable"}',headers={'Content-Type':'application/json'})).close()
    open_app()
    run('wait','--fn','!!window.pmAccount && !document.body.classList.contains("account-locked")')
    run('click','[data-view="ppt"]')
    run('wait','--fn','!!document.querySelector("[data-action=resume]")')
    check('PPT recoverable history has continue button', js('document.querySelector("[data-action=resume]").textContent.includes("继续生成")'))
    run('screenshot',str(OUT/'recovery-before.png'))
    run('click','[data-action="resume"]')
    run('wait','--fn','document.querySelector("#ppt-result-panel").hidden===false')
    check('PPT retry displays existing artifact',js('!!document.querySelector("a[href*=synthetic-resume][download]")'))
    check('PPT retry kept one presentation',js('(async()=>{const r=await fetch("/api/ppt/list");const d=await r.json();return d.items.length===1&&d.items[0].id==="synthetic-resume"&&d.items[0].status==="done"})()'))
    run('screenshot',str(OUT/'recovery-after.png'))
    stream_counts=[int(n) for n in re.findall(r'SSE subscriber (?:added|removed), total=(\d+)',(OUT/'server.log').read_text(encoding='utf-8',errors='replace'))]
    check('SSE subscriptions stay bounded across repeated page navigation',bool(stream_counts) and max(stream_counts)<=2)
finally:
    try:run('close')
    finally:
        server.terminate()
        try:server.wait(timeout=10)
        except subprocess.TimeoutExpired:server.kill();server.wait()
        log.close();temporary.cleanup()
