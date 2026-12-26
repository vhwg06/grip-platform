"""Hosted infrastructure verification + run one exact independent QA script.
Infrastructure assertions are not independent QA acceptance. The independent script's
own observations are preserved verbatim except literal credential redaction.
"""
import json,os,sys,subprocess,pathlib,re,urllib.request
from playwright.sync_api import sync_playwright
script=pathlib.Path(sys.argv[1]);out=pathlib.Path(sys.argv[2]);web=os.environ["QA_WEB_URL"];api=os.environ["QA_API_URL"]
assert web.startswith("http://127.0.0.1:") and api.startswith(web+"/api/v1")
assert not {"DATABASE_URL","REDIS_URL","PGPASSWORD","ADMIN_TOKEN","ADMIN_SUPPORT_TOKEN","GITHUB_TOKEN","GITHUB_WORKSPACE"} & os.environ.keys()
secret_values=[v for k,v in os.environ.items() if k.endswith("_PASSWORD") and v]
def redact(text):
 for value in secret_values: text=text.replace(value,"[REDACTED]")
 text=re.sub(r"(?i)(Bearer\s+)[A-Za-z0-9._-]{16,}",r"\1[REDACTED]",text)
 text=re.sub(r'(?i)("(?:password|token|cookie|authorization|access_token|refresh_token)"\s*:\s*")[^"]+(")',r"\1[REDACTED]\2",text)
 return text
def sanitized_write(path,text):path.write_text(redact(text),encoding="utf-8")
smoke={}
try:
 with urllib.request.urlopen(web+"/readyz",timeout=10) as r:smoke["ready"]=json.load(r)
 assert smoke["ready"]["postgres"] and smoke["ready"]["redis"]
 with sync_playwright() as pw:
  browser=pw.chromium.launch(executable_path=os.environ["CHROMIUM"],headless=True,args=["--no-sandbox"])
  page=browser.new_page(viewport={"width":390,"height":844},locale="vi-VN")
  responses=[]
  page.on("response",lambda r:responses.append((r.url,r.status)))
  page.goto(web,wait_until="networkidle",timeout=30000)
  page.get_by_role("main").wait_for()
  page.get_by_role("heading",name="Ghế băng").wait_for(timeout=15000)
  assert any(url.startswith(api+"/catalog/") and status==200 for url,status in responses)
  smoke["browser_title"]=page.title();smoke["actual_catalog_http"]=True
  page.screenshot(path=str(out/"public-smoke.png"))
  browser.close()
 smoke["infrastructure_pass"]=True
except Exception as e:
 smoke["infrastructure_pass"]=False;smoke["error"]=str(e)
sanitized_write(out/"smoke.json",json.dumps(smoke,ensure_ascii=False,indent=2))
if not smoke.get("infrastructure_pass"):sys.exit(1)
try:
 proc=subprocess.run([sys.executable,str(script)],cwd=out,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,timeout=240,check=False)
 sanitized_write(out/"qa-stdout.txt",proc.stdout[-100000:]);exit_code=proc.returncode
except subprocess.TimeoutExpired:
 sanitized_write(out/"qa-stdout.txt","Independent script exceeded bounded four-minute host timeout.");exit_code=124
trace=out/"transitions.json";summary={"candidate":"acf89a0fc854db565cd49e562d9ab06cfadf5f53","qa_script_commit":"b11c00bcb7662ceec300c447bddd4ad5a08fe2ae","infrastructure_pass":True,"independent_exit_code":exit_code,"independent_artifact_exists":trace.is_file(),"acceptance":"NOT DETERMINED; independent QA observations only"}
if trace.is_file() and not trace.is_symlink():
 raw=trace.read_text();sanitized_write(trace,raw)
 obj=json.loads(trace.read_text())
 rows=obj.get("transitions",[])
 summary["independent_transition_cases"]=len(rows)
 summary["independent_observed_events"]=sum(len(x.get("events",[])) for x in rows)
 summary["independent_case_errors"]=sum("error" in x for x in rows)
summary["runner_verified"]=exit_code==0 and summary.get("independent_transition_cases")==6 and summary.get("independent_observed_events",0)>0
sanitized_write(out/"runner-result.json",json.dumps(summary,ensure_ascii=False,indent=2))
sys.exit(0 if summary["runner_verified"] else 2)
