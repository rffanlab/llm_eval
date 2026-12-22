from pathlib import Path
import hashlib,json,csv,statistics as st
import export_metrics as em
a=em.aggregate
root=Path('results')
folder=next(root.iterdir())
reviews={}
for p in root.glob('*/*/main/local/W*/result.json'):
 d=a.load(p);text=d.get('content','')
 if not text: scores=[0]*4;reason='生成上限内未交付正文。'
 elif d['task']=='W01': scores=[5,5,5,5];reason='通过数和耗时准确，明确样本局限，没有外推长期或价格结论。'
 elif 'short' in p.parts: scores=[5,5,4,4];reason='区分两版证据，云端范围、复核责任和退出阈值明确。试用十篇是方案建议，部分禁用条款略重复。'
 else: scores=[5,5,4,4];reason='覆盖资料边界、人工复核、量化退出和成本未知。执行安排重复前文，对泄露风险应强调立即处置。'
 reviews[p.relative_to(root).as_posix()]=dict(answer_sha256=hashlib.sha256(text.encode()).hexdigest(),scores=dict(zip(['facts','completeness','clarity','usability'],scores)),critical_fact_error=False,rationale=reason)
def dump(p,d):Path(p).write_text(json.dumps(d,ensure_ascii=False,indent=2),encoding='utf8')
dump('editorial.json',{'reviewer':'Codex，非用户验收','reviews':reviews})
em.export(root,Path('metrics'),Path('editorial.json'))
rows=list(csv.DictReader(open('metrics/rounds.csv',encoding='utf-8-sig')))
for k in ['main','extended']:
 for p in sorted((folder/k).rglob('result.json')):
  d=a.load(p);resp=d.get('response') or {}
  turns=d.get('turns') or [resp]
  ok=d['grade']['pass'] if k=='main' else d['complete_hard']
  rel=p.relative_to(root).as_posix()
  if rel in reviews:ok=ok and a.editorial_review(reviews[rel],d.get('content',''))['pass']
  item=a.work_unit(d,turns,'gufo-hip',d.get('elapsed_s'),ok)
  item.update(result_file=rel,resources=a.resources(p.parent/'resources.jsonl'),length_qualified=d.get('length_qualified'))
  rows.append(em._flat(item,folder.name,k,d['task']))
with open('metrics/all.csv','w',encoding='utf-8-sig',newline='') as o:
 w=csv.DictWriter(o,fieldnames=em.CSV_FIELDS,extrasaction='ignore');w.writeheader();w.writerows(rows)
lines=['# Muse Glimmer 1.5 30B INT4 · Gufo HIP + DFlash2','', '每轮先汇总原生计算量和毫秒。输入含缓存，生成含推理。速度单位为 token/s，等待单位为秒。横线表示该项不适用或原生数据缺失。写作含独立编辑审读。','', '|组别|题目|轮|结果|输入|缓存|生成|Prefill|Decode|等待|','|---|---|---:|---|---:|---:|---:|---:|---:|---:|']
for r in rows:
 def f(k):return str(round(float(r[k]),2)) if r.get(k) not in ('',None) else '—'
 ok=r['length_qualified'] if r['analysis']=='speed' else r['strict_pass']
 lines.append('|'+ '|'.join([r['analysis'],r['case']+(r.get('stage') or ''),str(r['round']),{'True':'通过','False':'未过'}.get(str(ok),'—')]+[f(k) for k in ['api_input_tokens','cache_tokens','api_output_tokens','prefill_tokens_s','decode_tokens_s','wall_s']])+'|')
Path('逐题明细.md').write_text('\n'.join(lines),encoding='utf8')
for k in sorted(set(r['analysis'] for r in rows)):
 g=[r for r in rows if r['analysis']==k];print(k,len(g),sum(str(r['strict_pass'])=='True' for r in g))
print('missing',[(r['analysis'],r['case']) for r in rows if not r.get('decode_tokens_s')])
