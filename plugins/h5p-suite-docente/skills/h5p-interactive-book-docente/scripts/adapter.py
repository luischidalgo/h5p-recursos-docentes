"""Narrow Copilot adapter. Does not implement an H5P engine or player."""
import argparse, hashlib, json, os, re, stat, subprocess, sys, zipfile
from pathlib import Path, PurePosixPath
PLUGIN = Path(__file__).resolve().parents[3]
REQUIRED = {'MANIFEST_DISENO.json','GUION_PEDAGOGICO.md','SOURCE_LEDGER.json','ACTIVIDADES.json','RECURSOS.json','QA_DISENO.json','INSTRUCCIONES_CODEX.md'}
HEX = re.compile(r'^[0-9a-f]{64}$')
class Blocked(Exception): pass

def digest(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''): h.update(b)
    return h.hexdigest()
def check_hash(path, expected):
    if not isinstance(expected,str) or not HEX.fullmatch(expected.lower()): raise Blocked('INVALID_SHA256')
    if not path.is_file() or path.is_symlink(): raise Blocked('FILE_MISSING_OR_LINK')
    if digest(path)!=expected.lower(): raise Blocked('HASH_MISMATCH')
def safe_name(name):
    # Reject ambiguous Windows paths, ADS, traversal, special device names, and controls.
    parts=name.rstrip('/').split('/')
    if not name or name.startswith('/') or '\\' in name or any(not p or p in {'.','..'} or p.endswith((' ','.')) or re.search(r'[\x00-\x1f<>:"|?*]',p) or p.split('.')[0].upper() in {'CON','PRN','AUX','NUL',*(f'COM{i}' for i in range(1,10)),*(f'LPT{i}' for i in range(1,10))} for p in parts): raise Blocked('UNSAFE_ZIP_PATH')
    return '/'.join(parts)
def safe_json(data):
    def pairs(items):
        out={}
        for k,v in items:
            if k in out: raise Blocked('DUPLICATE_JSON_KEY')
            out[k]=v
        return out
    def invalid(x): raise Blocked('NONFINITE_JSON')
    return json.loads(data.decode('utf-8-sig'),object_pairs_hook=pairs,parse_constant=invalid)
def inspect_zip(path, expected, kind):
    check_hash(path,expected)
    if path.stat().st_size>256*1024*1024: raise Blocked('ZIP_SIZE_LIMIT')
    with zipfile.ZipFile(path) as z:
        members={}; seen=set(); directories=set(); total=0
        if len(z.infolist())>10000: raise Blocked('ZIP_ENTRY_LIMIT')
        for m in z.infolist():
            n=safe_name(m.filename); key=n.casefold()
            if key in seen: raise Blocked('DUPLICATE_ZIP_PATH')
            seen.add(key)
            mode=stat.S_IFMT(m.external_attr>>16)
            if mode not in (0,stat.S_IFREG,stat.S_IFDIR) or m.flag_bits&1: raise Blocked('UNSAFE_ZIP_ENTRY')
            total+=m.file_size
            if total>512*1024*1024 or m.file_size>128*1024*1024: raise Blocked('ZIP_EXPANSION_LIMIT')
            if m.file_size>1024*1024 and m.file_size>200*max(1,m.compress_size): raise Blocked('ZIP_RATIO_LIMIT')
            if m.is_dir(): directories.add(n)
            else: members[n]=m
        keys={n.casefold() for n in members}
        for n in set(members)|directories:
            p=PurePosixPath(n)
            if any(str(a).casefold() in keys for a in p.parents if str(a)!='.'): raise Blocked('ZIP_PATH_COLLISION')
        if z.testzip() is not None: raise Blocked('ZIP_CRC_ERROR')
        if kind=='design':
            if set(members)!=REQUIRED: raise Blocked('DESIGN_CONTRACT_FILES')
            for n in REQUIRED:
                if n.endswith('.json'): safe_json(z.read(n))
            if 'HANDOFF_BINDING: EXTERNAL_MISSION_ONLY' not in z.read('INSTRUCCIONES_CODEX.md').decode('utf-8-sig'): raise Blocked('HANDOFF_BINDING_MISSING')
        elif kind=='assets':
            if 'assets/ASSET_MANIFEST.json' not in members or any(not n.startswith('assets/') for n in members): raise Blocked('ASSET_CONTRACT_FILES')
            safe_json(z.read('assets/ASSET_MANIFEST.json'))
        elif kind=='h5p':
            if not {'h5p.json','content/content.json'}<=set(members): raise Blocked('H5P_CONTRACT_FILES')
            manifest=safe_json(z.read('h5p.json')); safe_json(z.read('content/content.json'))
            if not isinstance(manifest,dict) or manifest.get('mainLibrary')!='H5P.InteractiveBook': raise Blocked('H5P_TYPE_UNSUPPORTED')
        return {'kind':kind,'sha256':expected.lower(),'files':len(members),'bytes':total}
def is_reparse(p):
    st = p.lstat()
    return p.is_symlink() or bool(getattr(st, 'st_file_attributes', 0) & 0x400) or getattr(p, 'is_junction', lambda: False)()

def doctor(root=PLUGIN, mode='auto'):
    # Single integrity manifest. Publication evidence is maintained outside runtime.
    # Old mode arguments are compatibility aliases only, never a bypass.
    if mode not in {'release','pilot','auto'}: raise Blocked('UNKNOWN_DOCTOR_MODE')
    runtime=root/'runtime'
    if not runtime.is_dir() or is_reparse(runtime): raise Blocked('RUNTIME_DIRECTORY_INVALID')
    for name in ('PILOT_LOCK.json','RELEASE_LOCK.json'):
        if (runtime/name).exists() or (runtime/name).is_symlink(): raise Blocked('LEGACY_RUNTIME_REQUIRES_MAINTAINER_MIGRATION')
    manifest=runtime/'RUNTIME_MANIFEST.json'
    if not manifest.is_file() or is_reparse(manifest): raise Blocked('RUNTIME_MANIFEST_MISSING')
    d=safe_json(manifest.read_bytes())
    if not isinstance(d,dict) or d.get('schema_version')!=1 or d.get('kind')!='H5P_RUNTIME_INTEGRITY': raise Blocked('RUNTIME_MANIFEST_SCHEMA')
    files=d.get('files')
    if not isinstance(files,dict) or not files: raise Blocked('RUNTIME_INVENTORY_MISSING')
    actual=set()
    for p in runtime.rglob('*'):
        if is_reparse(p): raise Blocked('RUNTIME_LINK')
        if p.is_file() and p!=manifest: actual.add(p.relative_to(runtime).as_posix())
    required={'entrypoints/build.ps1','entrypoints/view.ps1','entrypoints/stop-view.ps1','python/python.exe','app/build_v043.py','app/player_server.py'}
    if set(files)!=actual or not required<=actual: raise Blocked('RUNTIME_INVENTORY_MISMATCH')
    for n,h in files.items():
        if safe_name(n)!=n: raise Blocked('RUNTIME_PATH')
        check_hash(runtime/n,h)
    return {'status':'PASS','scope':'runtime_integrity_only','manifest_sha256':digest(manifest),'runtime_files':len(files)}

def operational_doctor(root=PLUGIN):
    return doctor(root)

def input_hash(path, expected):
    if expected is not None:
        return expected, 'external_hash_supplied'
    if not path.is_file() or is_reparse(path):
        raise Blocked('INPUT_MISSING_OR_LINK')
    return digest(path), 'local_hash_only'

def outside_installation(path):
    if path is None:
        return
    resolved = path.resolve()
    if resolved.is_relative_to(PLUGIN.resolve()):
        raise Blocked('WORK_PATH_INSIDE_INSTALLATION')
    for parent in (path.absolute(), *path.absolute().parents):
        if parent.exists() and is_reparse(parent):
            raise Blocked('WORK_PATH_REPARSE_POINT')

def preflight(a):
    design_hash, design_scope = input_hash(a.design, a.design_sha256)
    out=[dict(inspect_zip(a.design,design_hash,'design'),hash_scope=design_scope)]
    if a.assets is None and a.assets_sha256 is not None: raise Blocked('ASSET_PAIR_REQUIRED')
    if a.assets is not None:
        assets_hash, scope = input_hash(a.assets, a.assets_sha256)
        out.append(dict(inspect_zip(a.assets,assets_hash,'assets'),hash_scope=scope))
    return {'status':'PASS','scope':'transfer_structure_only','packages':out}

def validate_native_build_result(output_dir):
    """Accept only a complete, self-contained result with one hashed H5P file."""
    output_dir=Path(output_dir)
    if output_dir.is_symlink() or getattr(output_dir,'is_junction',lambda:False)() or not output_dir.is_dir():
        raise Blocked('NATIVE_OUTPUT_DIRECTORY_INVALID')
    root=output_dir.resolve(strict=True)
    result_path=output_dir/'SUITE_EXECUTION_RESULT.json'
    if result_path.is_symlink() or getattr(result_path,'is_junction',lambda:False)() or not result_path.is_file():
        raise Blocked('NATIVE_RESULT_MISSING_OR_LINK')
    result=safe_json(result_path.read_bytes())
    if not isinstance(result,dict) or result.get('schema_version')!=1 or not isinstance(result.get('request_id'),str) or not result['request_id'].strip():
        raise Blocked('NATIVE_RESULT_SCHEMA_INVALID')
    if result.get('status')!='COMPLETE':
        raise Blocked('NATIVE_BUILD_STATUS_NOT_COMPLETE')
    if result.get('blockers') not in (None,[]) or result.get('warnings') not in (None,[]):
        raise Blocked('NATIVE_BUILD_HAS_WARNINGS_OR_BLOCKERS')
    artifacts=result.get('artifacts')
    if not isinstance(artifacts,list):
        raise Blocked('NATIVE_ARTIFACTS_INVALID')
    candidates=[]
    for artifact in artifacts:
        if not isinstance(artifact,dict):
            raise Blocked('NATIVE_ARTIFACT_INVALID')
        raw_path=artifact.get('path')
        if not isinstance(raw_path,str) or not raw_path.strip():
            raise Blocked('NATIVE_ARTIFACT_PATH_MISSING')
        proposed=Path(raw_path)
        if not proposed.is_absolute():
            proposed=output_dir/proposed
        try:
            resolved=proposed.resolve(strict=True)
            resolved.relative_to(root)
        except (OSError,ValueError,RuntimeError):
            raise Blocked('NATIVE_ARTIFACT_PATH_ESCAPE')
        if proposed.is_symlink() or getattr(proposed,'is_junction',lambda:False)() or not resolved.is_file():
            raise Blocked('NATIVE_ARTIFACT_FILE_INVALID')
        expected=artifact.get('sha256')
        if not isinstance(expected,str) or not HEX.fullmatch(expected.lower()):
            raise Blocked('NATIVE_ARTIFACT_HASH_MISSING')
        check_hash(resolved,expected)
        if type(artifact.get('bytes')) is not int or artifact['bytes'] != resolved.stat().st_size:
            raise Blocked('NATIVE_ARTIFACT_SIZE_MISMATCH')
        audience=artifact.get('audience')
        if audience not in {'student_resource_candidate','teacher_only','internal_qa'}: raise Blocked('NATIVE_ARTIFACT_AUDIENCE_INVALID')
        if 'teacher_only' in resolved.relative_to(root).parts and audience!='teacher_only': raise Blocked('TEACHER_ARTIFACT_AUDIENCE_INVALID')
        if resolved.suffix.lower()=='.h5p':
            if audience!='student_resource_candidate': raise Blocked('NATIVE_H5P_AUDIENCE_INVALID')
            candidates.append((resolved,expected.lower()))
    if len(candidates)!=1:
        raise Blocked('NATIVE_H5P_ARTIFACT_COUNT_INVALID')
    candidate,sha=candidates[0]
    return {'status':'COMPLETE','scope':'verified_native_candidate','candidate':str(candidate),'sha256':sha}
def invoke(name, argv):
    # Only fixed, trusted release scripts; no shell and no commands from input documents.
    if os.name!='nt': raise Blocked('WINDOWS_RUNTIME_REQUIRED')
    ps=Path(os.environ['SystemRoot'])/'System32/WindowsPowerShell/v1.0/powershell.exe'
    script=PLUGIN/'runtime/entrypoints'/f'{name}.ps1'
    return subprocess.run([str(ps),'-NoProfile','-NonInteractive','-File',str(script),*argv],shell=False,check=False,timeout=1800).returncode
def main():
    p=argparse.ArgumentParser(); subs=p.add_subparsers(dest='cmd',required=True); q=subs.add_parser('doctor'); q.add_argument('--mode',choices=('release','pilot','auto'),default='auto')
    for name in ('preflight','build'):
        q=subs.add_parser(name); q.add_argument('--design',type=Path,required=True); q.add_argument('--design-sha256'); q.add_argument('--assets',type=Path); q.add_argument('--assets-sha256');
        if name=='build': q.add_argument('--output',type=Path,required=True)
    q=subs.add_parser('view'); q.add_argument('--h5p',type=Path,required=True); q.add_argument('--sha256',required=True); q.add_argument('--state-dir',type=Path)
    a=p.parse_args()
    try:
        if a.cmd=='doctor': result=operational_doctor() if a.mode=='auto' else doctor(mode=a.mode)
        elif a.cmd=='preflight': result=preflight(a)
        elif a.cmd=='build':
            operational_doctor(); outside_installation(a.output)
            transfer=preflight(a)['packages']
            if a.output.exists(): raise Blocked('OUTPUT_MUST_BE_NEW')
            argv=['-Design',str(a.design.resolve()),'-DesignSha256',transfer[0]['sha256'],'-Output',str(a.output.resolve())]
            if a.assets: argv+=['-Assets',str(a.assets.resolve()),'-AssetsSha256',transfer[1]['sha256']]
            code=invoke('build',argv)
            if code: raise Blocked('NATIVE_BUILD_FAILED')
            result=validate_native_build_result(a.output)
            result['input_hash_scope']=[item['hash_scope'] for item in transfer]
        else:
            operational_doctor(); outside_installation(a.state_dir); inspect_zip(a.h5p,a.sha256,'h5p'); view_args=['-H5P',str(a.h5p.resolve()),'-Sha256',a.sha256.lower()]
            if a.state_dir: view_args += ['-StateDir',str(a.state_dir.resolve())]
            code=invoke('view',view_args);
            if code: raise Blocked('NATIVE_VIEW_FAILED')
            result={'status':'VIEW_LAUNCH_RETURNED','scope':'not_runtime_QA'}
        print(json.dumps(result,ensure_ascii=False));return 0
    except (Blocked,OSError,ValueError,RuntimeError,KeyError,TypeError,AttributeError,zipfile.BadZipFile,subprocess.TimeoutExpired) as exc:
        print(json.dumps({'status':'BLOCKED','code':str(exc) if isinstance(exc,Blocked) else type(exc).__name__},ensure_ascii=False));return 3
if __name__=='__main__': sys.exit(main())
