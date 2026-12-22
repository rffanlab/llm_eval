"""Two-second RAM/GPU samples. No model processes or credentials are logged."""
import ctypes,json,pathlib,sys,time,os
def cpu_jiffies():
 try:
  fields=pathlib.Path('/proc/stat').read_text().splitlines()[0].split()[1:9]
  if len(fields)!=8:return None
  return {'user':int(fields[0]),'nice':int(fields[1]),'system':int(fields[2]),'idle':int(fields[3]),'iowait':int(fields[4]),'irq':int(fields[5]),'softirq':int(fields[6]),'steal':int(fields[7])}
 except (OSError,ValueError):return None
def snapshot():
 p=pathlib.Path;memory={line.split(':')[0]:int(line.split()[1])*1024 for line in p('/proc/meminfo').read_text().splitlines() if line.startswith(('MemTotal:','MemAvailable:','SwapTotal:','SwapFree:'))}
 row={'epoch':time.time(),**memory,'loadavg':os.getloadavg(),'gpu':[],'temperatures_millic':{},'cpu_jiffies':cpu_jiffies(),'cpu_active_pct':None,'cpu_iowait_pct':None}
 for d in p('/sys/class/hwmon').glob('hwmon*'):
  try:
   name=(d/'name').read_text().strip()
   for sensor in d.glob('temp*_input'):row['temperatures_millic'][name+'/'+sensor.name]=int(sensor.read_text())
  except (OSError,ValueError):pass
 pid=os.environ.get('EVAL_ENGINE_PID')
 if pid:
  try:row['engine_memory_bytes']={line.split(':')[0]:int(line.split()[1])*1024 for line in p('/proc',pid,'status').read_text().splitlines() if line.startswith(('VmRSS:','VmLck:','VmPTE:','VmSwap:'))}
  except OSError:pass
 for d in p('/sys/class/drm').glob('card*/device'):
  if '-' in d.parent.name or not (d/'mem_info_gtt_used').exists():continue
  vals={k:int((d/f).read_text()) for k,f in [('VRAM','mem_info_vram_used'),('GTT','mem_info_gtt_used'),('VRAM_total','mem_info_vram_total'),('GTT_total','mem_info_gtt_total')] if (d/f).exists()};row['gpu'].append({'backend':'amdgpu','pci':d.resolve().name,'gpu_util_pct':int((d/'gpu_busy_percent').read_text()) if (d/'gpu_busy_percent').exists() else None,**vals})
 return row
def sampler(stop,path):
 if sys.platform=='win32':return
 with path.open('a',encoding='utf-8') as f:
  previous=None
  while not stop.is_set():
   row=snapshot();current=row['cpu_jiffies']
   if previous is not None and current is not None:
    total=sum(current.values())-sum(previous.values());idle=current['idle']-previous['idle'];iowait=current['iowait']-previous['iowait']
    if total>0 and all(current[k]>=previous[k] for k in current) and idle+iowait<=total:row['cpu_active_pct']=100*(total-idle-iowait)/total;row['cpu_iowait_pct']=100*iowait/total
   previous=current
   f.write(json.dumps(row)+'\n');f.flush();stop.wait(2)
