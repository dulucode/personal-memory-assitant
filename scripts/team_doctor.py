"""Read-only local operator checks. Does not import the app or change trust/firewall."""
import argparse
from datetime import datetime, timezone
import http.client
import json
from pathlib import Path
import shutil
import sqlite3
import ssl
import sys
from urllib.parse import urlsplit


def inspect(data_dir, url=None, cert=None):
    result={'generated_at':datetime.now(timezone.utc).isoformat(),'read_only':True,'checks':[]}
    def add(name,passed,detail):result['checks'].append({'name':name,'passed':passed,'detail':detail})
    path=Path(data_dir).resolve()
    if not path.is_dir():
        add('data_directory',False,'数据目录不存在；未创建目录');result['healthy']=False;return result
    free=shutil.disk_usage(path).free
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
    from backend.deployment_checks import readiness
    result['storage_readiness']=readiness(path)
    add('storage_readiness',result['storage_readiness']['ready'],'只读SQLite及磁盘检查，不验证可写性或模型接口')
    add('disk_space',free>=512*1024*1024,{'free_bytes':free,'warning_below_bytes':512*1024*1024})
    dbpath=path/'teams.sqlite3'
    if not dbpath.exists():add('team_database',True,'尚未创建团队数据库')
    else:
        db=None
        try:
            db=sqlite3.connect(dbpath.as_uri()+'?mode=ro',uri=True,timeout=3)
            db.execute('PRAGMA query_only=ON')
            version=db.execute('PRAGMA user_version').fetchone()[0]
            check=db.execute('PRAGMA quick_check').fetchmany(10)
            foreign=db.execute('PRAGMA foreign_key_check').fetchmany(10)
            add('schema_version',version in (1,2,3,4),{'version':version,'supported':[1,2,3,4]})
            add('sqlite_structure',check==[('ok',)],'通过' if check==[('ok',)] else '结构检查失败，未输出业务内容')
            add('foreign_keys',not foreign,{'violations_up_to_10':len(foreign)})
            missing=db.execute('SELECT count(*) FROM documents d WHERE NOT EXISTS(SELECT 1 FROM document_search f WHERE f.id=d.id AND f.space=d.space)').fetchone()[0]
            orphan=db.execute('SELECT count(*) FROM document_search f WHERE NOT EXISTS(SELECT 1 FROM documents d WHERE d.id=f.id AND d.space=f.space)').fetchone()[0]
            files=db.execute('SELECT count(*) FROM files WHERE size!=length(content)').fetchone()[0]
            add('team_data_structure',not(missing or orphan or files),{'missing_index':missing,'orphan_index':orphan,'file_size_mismatches':files,'full_attachment_hash_checked':False})
            if version>=3:
                sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
                from backend.team_index import health
                passages=health(db)
                add('passage_index',not any(passages.values()),passages)
        except sqlite3.Error:add('team_database',False,'无法读取数据库，请检查占用、权限或损坏情况；未修改数据库')
        finally:
            if db is not None:db.close()
    if url:
        endpoint=urlsplit(url)
        if endpoint.scheme!='https' or not endpoint.hostname or endpoint.username or endpoint.password or endpoint.query or endpoint.fragment:
            add('https_health',False,'仅接受不含凭据的 HTTPS 服务地址')
        elif not cert or not Path(cert).is_file():add('https_health',False,'需要指定当前服务的公开证书文件进行验证')
        else:
            conn=None
            try:
                context=ssl.create_default_context(cafile=str(cert))
                conn=http.client.HTTPSConnection(endpoint.hostname,endpoint.port or 443,context=context,timeout=5)
                conn.request('GET','/health');response=conn.getresponse();raw=response.read(4097)
                try:body=json.loads(raw) if len(raw)<=4096 else {}
                except (ValueError,UnicodeError):body={}
                contract=isinstance(body,dict) and body.get('status')=='ok' and isinstance(body.get('version'),str)
                add('https_health',response.status==200 and contract,{'status':response.status,'certificate_verified':True,'application_contract_valid':contract})
            except (OSError,ssl.SSLError,http.client.HTTPException):add('https_health',False,'HTTPS 或证书验证未通过；未跳过证书验证')
            finally:
                if conn:conn.close()
    result['healthy']=all(c['passed'] for c in result['checks'])
    result['limits']='本机只读检查；不代表另一台电脑可达，也不证明附件完整哈希或完整恢复成功。'
    return result


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--data-dir',required=True);parser.add_argument('--url');parser.add_argument('--cert');parser.add_argument('--output')
    args=parser.parse_args();value=inspect(args.data_dir,args.url,args.cert)
    raw=json.dumps(value,ensure_ascii=False,indent=2)
    if args.output:Path(args.output).write_text(raw,encoding='utf-8')
    print(raw);return 0 if value['healthy'] else 1


if __name__=='__main__':raise SystemExit(main())
