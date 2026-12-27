import sqlite3,json,time,random,urllib.request,statistics as st
c=sqlite3.connect('data/ohcp/ohcp.sqlite3')
q="""select t.id,t.text,t.words from turn t join speaker v on v.id=t.speaker_id where v.role='interviewee' and t.words>=20"""
rows=c.execute(q).fetchall(); n=len(rows); w=sum(r[2] for r in rows)
print("eligible interviewee turns (20+ words):",n,"words:",w)
random.seed(20261227); s=random.sample(rows,40)
codes="A: names a school or university the speaker attended\nB: names a person who mentored or influenced the speaker\nC: gives advice for a career"
schema={"type":"object","properties":{k:{"type":"string","enum":["present","absent","uncertain"]} for k in "ABC"},"required":list("ABC")}
times=[];ws=[]
for i,t,wd in s:
    body={"model":"qwen3:14b","stream":False,"think":False,"format":schema,"options":{"temperature":0,"seed":1,"num_ctx":8192},
      "messages":[{"role":"system","content":"Code the passage for each code. Answer present only if the passage says it outright.\n"+codes},{"role":"user","content":t}]}
    t0=time.time(); r=urllib.request.urlopen(urllib.request.Request("http://localhost:11434/api/chat",json.dumps(body).encode(),{"Content-Type":"application/json"})).read(); times.append(time.time()-t0); ws.append(wd)
print("sample 40: mean %.2fs median %.2fs max %.2fs; mean words %.0f"%(st.mean(times),st.median(times),max(times),st.mean(ws)))
print("seconds per 1,000 words: %.2f"%(sum(times)/sum(ws)*1000))
print("projected hours for all eligible turns, 3 codes per call: %.1f"%(sum(times)/sum(ws)*w/3600))
