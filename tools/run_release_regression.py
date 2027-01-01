"""Fixed offline regression suite; actual normal-entry play is a separate gate."""
from pathlib import Path
import datetime, json, os, platform, subprocess, sys, tempfile
root=Path(__file__).resolve().parents[1]
stamp=datetime.datetime.now().strftime('%Y%m%d-%H%M%S')
out=root/'qa'/'release-regression'/stamp;out.mkdir(parents=True,exist_ok=False)
tests=[('R01',['main.py','--smoke-test']),('R02',['tools/test_prologue.py']),('R03',['tools/test_chapter_redesign.py']),('R04a',['tools/test_combat_sp.py']),('R04b',['tools/test_combat_sp_curve.py']),('R05/R09',['tools/test_enemy_tactics.py']),('R06a',['tools/test_boss_exit_portal.py']),('R06b',['tools/test_echo_guidance.py']),('R07',['tools/test_first_guardian.py']),('R08a',['tools/net_coop_aggro_smoke.py']),('R08b',['tools/net_coop_combat_smoke.py']),('R08c',['tools/net_coop_dungeon_smoke.py']),('R11',['tools/test_early_ui_quickslots.py']),('R12',['tools/test_sprint_mechanics.py']),('R13',['tools/test_combat_visual_feedback.py']),('R14',['tools/test_npc_voice.py']),('R15',['tools/test_bgm_lazy_startup.py']),('R16',['tools/test_hud_warmup.py']),('R17',['tools/test_korean_keyboard.py'])]
records=[]
env=dict(os.environ,DD_PREVIEW_OFFLINE='1',DD_NO_BGM='1',SDL_VIDEODRIVER='dummy',SDL_AUDIODRIVER='dummy',PYTHONUTF8='1',PYTHONIOENCODING='utf-8')
for case,args in tests:
    with tempfile.TemporaryDirectory(prefix='dd-release-regression-') as profile:
        try:
            result=subprocess.run([sys.executable,*args],cwd=root,env=dict(env,DD_PREVIEW_DATA_DIR=profile),capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=240)
            code=result.returncode;log=result.stdout+result.stderr
        except subprocess.TimeoutExpired as e:
            code=124;log=str(e)
        f=out/(case.replace('/','-')+'.log');f.write_text(log,encoding='utf-8')
        records.append(dict(id=case,command=args,status='PASS' if code==0 else 'FAIL',returncode=code,log=f.name))
        print(case,records[-1]['status'],flush=True)
        if code: print(log[-6000:],flush=True)
        (out/'summary.json').write_text(json.dumps({'date':stamp,'python':sys.version,'platform':platform.platform(),'results':records,'real_play':'Separate mandatory gate; not exercised by this runner','packaged_platforms':'Separate mandatory gate'},ensure_ascii=False,indent=2),encoding='utf-8')
print(out,flush=True)
sys.exit(0 if all(x['returncode']==0 for x in records) else 1)
