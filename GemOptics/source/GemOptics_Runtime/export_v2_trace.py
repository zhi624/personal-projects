from pathlib import Path
import subprocess,shutil,json,csv
R=Path(__file__).resolve().parent;T=Path(__import__('tempfile').gettempdir())/'GemOpticsV2Trace_20261203';D=R/'Evidence/V2/TraceExport';D.mkdir(exist_ok=True)
assert (T/'trace.utrace').exists()
lines=[f'TimingInsights.ExportTimers "{(T/"timers.csv").as_posix()}"',f'TimingInsights.ExportTimerStatistics "{(T/"gpu_statistics.csv").as_posix()}" -threads="GPU*" -sortBy=TotalInclusiveTime -sortOrder=Descending',f'TimingInsights.ExportTimingEvents "{(T/"gpu_events.csv").as_posix()}" -threads="GPU*" -columns=ThreadId,ThreadName,TimerId,TimerName,StartTime,EndTime,Duration,Depth',f'TimingInsights.ExportTimerStatistics "{(T/"manager_statistics.csv").as_posix()}" -threads="GameThread" -timers="GemManagerTick"']
(T/'export.rsp').write_text('\n'.join(lines),encoding='utf-8-sig')
args=['C:/Program Files/Epic Games/UE_5.7/Engine/Binaries/Win64/UnrealInsights.exe','-OpenTraceFile='+(T/'trace.utrace').as_posix(),'-AutoQuit','-NoUI','-ExecOnAnalysisCompleteCmd=@='+(T/'export.rsp').as_posix(),'-ABSLOG='+(T/'export.log').as_posix()]
subprocess.run(args,timeout=120,check=True)
files=[]
for name in ['timers.csv','gpu_statistics.csv','gpu_events.csv','manager_statistics.csv','export.log','export.rsp']:
 p=T/name
 if p.exists():shutil.copy2(p,D/name);files.append({'file':name,'bytes':p.stat().st_size})
(D/'manifest.json').write_text(json.dumps(files,indent=2));print(json.dumps(files))
if (D/'manager_statistics.csv').exists():
 with (D/'manager_statistics.csv').open(encoding='utf-8-sig') as f:
  reader=csv.DictReader(f);columns=reader.fieldnames;rows=[x for x in reader if x['Name']=='GemManagerTick']
 with (D/'manager_only.csv').open('w',newline='',encoding='utf8') as f:
  writer=csv.DictWriter(f,fieldnames=columns);writer.writeheader();writer.writerows(rows)
(D/'NOTES.txt').write_text('Statistics times are seconds. GPU scopes span the whole trace, including startup and overlapping parent/child events. Do not sum them as gem cost. The engine did not honor the requested timer filter in manager_statistics.csv; manager_only.csv is manually filtered to GemManagerTick. Diagnostic trace is separate from the performance A/B.',encoding='utf8')
