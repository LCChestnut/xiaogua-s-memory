"""从本地 Markdown 生成离线阅读页。无网络、上传或定时功能。"""
from pathlib import Path
import re,html,posixpath
base=Path(__file__).resolve().parent
web=base/'阅读版'
web.mkdir(exist_ok=True)
e=html.escape
docs={p.relative_to(base).as_posix():p.read_text('utf8') for p in sorted(base.rglob('*.md'))}
def target(k):
 if k=='首页.html':return '../首页.html'
 assert k in docs,k
 return k[:-3].replace('/','-')+'.html'
def link(k):
 return '<a href="'+e(target(k))+'">'+e(docs[k].splitlines()[0][2:])+'</a>'
def inline(t,src):
 def change(m):
  name,d=m.groups()
  path,_,frag=html.unescape(d).partition('#')
  dst=posixpath.normpath(posixpath.join(posixpath.dirname(src),path))
  if frag:assert '\n## '+frag.upper()+'\n' in docs[dst],(src,d)
  return '<a href="'+e(target(dst)+('#'+frag if frag else ''))+'">'+name+'</a>'
 return re.sub(r'\[([^\]]+)\]\(([^)]+)\)',change,e(t))
style="""
*{box-sizing:border-box}body{margin:0;color:#203e37;background:#f8f6ed;font:17px/1.88 "Microsoft YaHei",sans-serif}main{max-width:980px;margin:auto;padding:0 28px 80px}header{background:#123e36;color:ivory;padding:38px 36px;border-radius:0 0 28px 28px;margin-bottom:24px}header p{font-size:15px;margin:6px 0;color:#e3eada}h1,h2{font-family:Georgia,"SimSun",serif;line-height:1.35;white-space:pre-wrap;overflow-wrap:anywhere}h1{font-size:clamp(28px,5vw,43px);margin:14px 0}h2{font-size:24px;margin:12px 0;color:#174e40}small{font:600 13px/1.7 Consolas,"Microsoft YaHei",sans-serif;letter-spacing:1px;color:#946134}header small{color:#f3c789}a{color:#136450;text-decoration:underline;text-underline-offset:4px;text-decoration-color:#adc9b8}a:hover{background:#fbeac7}nav{background:#f8f6ed;position:sticky;top:0;padding:12px 0;border-bottom:1px solid #d5dacd;z-index:2;display:flex;flex-wrap:wrap;gap:8px 18px;font-size:15px}article{padding:18px 0;border-bottom:1px solid #d5dacd;scroll-margin-top:94px}article:target{background:#fff0cd;padding:16px;border-radius:12px}p,pre{white-space:pre-wrap;overflow-wrap:anywhere;margin:11px 0}pre{background:#e8f0e7;border-left:3px solid #91b4a1;padding:16px;font:inherit;font-size:15px;border-radius:4px 12px 12px 4px}b,summary{font-size:15px;color:#206452}summary{cursor:pointer}details{margin:8px 0}.grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:13px;margin:18px 0 30px}.grid a{background:#fffefa;text-decoration:none;padding:17px;border-radius:14px;border:1px solid #dce1d7}.grid a:hover{background:#f9edcc}.grid span{display:block;color:#556c63;font-size:14px}input{font:inherit;padding:10px;width:100%;border:1px solid #b6cabc;border-radius:12px;background:white}footer{margin-top:24px;font-size:15px}#up{position:fixed;bottom:15px;right:12px;border-radius:24px;background:#1a5446;color:white;text-decoration:none;padding:6px 15px}article[hidden]{display:none}
@media(max-width:620px){main{padding:0 16px 70px}.grid{grid-template-columns:1fr}header{padding:23px}nav{font-size:14px;gap:6px 12px}body{font-size:16px}}
"""
js="""
function reveal(){let a=document.getElementById(location.hash.slice(1));if(a&&a.tagName==='ARTICLE'){if(a.hidden){let q=document.querySelector('input');q.value='';q.oninput()}let d=a.querySelector('details');if(d)d.open=true;a.scrollIntoView()}}
let q=document.querySelector('input');if(q){let rows=Array.from(document.querySelectorAll('article'));q.oninput=()=>{let t=q.value.trim().toLowerCase(),n=0;for(let a of rows){a.hidden=!a.textContent.toLowerCase().includes(t);if(!a.hidden)n++}document.getElementById('qty').textContent=n+' / '+rows.length};q.oninput()}
window.onhashchange=reveal;reveal()
"""
def shell(title,body,sub='小呱记忆库　/　拆分审核版',desc='',home=False):
 nav='' if home else '<nav><a href="../首页.html">首页</a><a href="主题-目录.html">主题</a><a href="查轮次.html">查轮次</a><a href="原文-目录.html">原文</a><a href="维护手册-目录.html">手册</a></nav>'
 return '<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta http-equiv="Content-Security-Policy" content="default-src \'none\';style-src \'unsafe-inline\';script-src \'unsafe-inline\'"><title>'+e(title)+' · 小呱档案</title><style>'+style+'</style><main id="top"><header><small>'+sub+'</small><h1>'+e(title)+'</h1><p>'+desc+'</p></header>'+nav+body+'<footer>小呱记忆库　 ·　 私人阅读　 /　 本地版</footer></main><a id="up" href="#top">↑</a><script>'+js+'</script></html>'
def write(p,t):p.write_text(t,'utf8',newline='\n')
def search(t):return '<p><input type="search" placeholder="'+t+'" aria-label="'+t+'"> <small id="qty"></small></p>'
rows=[];num=0
for k,t in docs.items():
 title,t=t.strip().split('\n',1)
 history=bool(re.fullmatch(r'原文/[A-Z]\d+\.md',k))
 group=[x for x in docs if posixpath.dirname(x)==posixpath.dirname(k) and not x.endswith('/目录.md')]
 b=search('查本卷全部文字') if history else ''
 active=detail=False
 for i,chunk in enumerate(re.split(r'(?ms)^~~~~~~~~text\n(.*?)\n~~~~~~~~$',t)):
  if i%2:b+='<pre>'+e(chunk)+'</pre>';continue
  for x in re.split(r'\n\n+',chunk.strip()):
   if not x:continue
   if x.startswith('## '):
    if detail:b+='</details>';detail=False
    if active:b+='</article>'
    active=True
    if k.startswith('主题/') and not k.endswith('目录.md'):num+=1
    key=x[3:].lower() if history else ''
    b+='<article'+(' id="'+key+'"' if key else '')+'><h2>'+inline(x[3:],k)+'</h2>'
    if history:
     assert re.fullmatch('[a-z][0-9]+',key)
     stamp,note=t.split(x+'\n\n',1)[1].split('\n\n')[:2]
     rows.append('<article><a href="'+target(k)+'#'+key+'">'+key.upper()+' · '+e(stamp)+'</a><p>'+e(note)+'</p></article>')
   elif x.startswith('**') and x.endswith('**'):
    if history and not detail:b+='<details><summary>展开双方原话</summary>';detail=True
    b+='<b>'+e(x[2:-2])+'</b>'
   else:b+='<p>'+inline(x,k)+'</p>'
 if detail:b+='</details>'
 if active:b+='</article>'
 if k in group and '/' in k:
  j=group.index(k)
  b+='<footer>'+('← '+link(group[j-1]) if j else '')+'　　'+(link(group[j+1])+' →' if j+1<len(group) else '')+'</footer>'
 write(web/target(k),shell(title[2:],b,desc='点轮次进入原话，浏览器后退可回到原处。' if k.startswith('主题/') else ''))
write(web/'查轮次.html',shell('查轮次',search('按编号、日期、话题或摘要查找，如 C164、钱包')+''.join(rows),desc='此页只检索摘要。点轮号展开原话，进入各卷后可查该卷全文。'))
def cards(ls):
 return '<div class="grid">'+''.join('<a href="阅读版/'+(target(k) if k.endswith('.md') else k)+'"><small>'+tag+'</small><br>'+name+'<span>'+hint+'</span></a>' for k,tag,name,hint in ls)+'</div>'
b='<h2>今天想从哪里开始？</h2>'+cards([('小呱入口.md','01　/　继续聊天','小呱，换窝啦','读核心记忆，再看上次聊到哪里。'),('AGENTS.md','02　/　接手维护','呱胳膊，来接班','先核对状态和手册，只读汇报。'),('维护手册/03_晚间流程.md','20:00　/　先交审','半自动更新流程','从补读、去重到交审，发布前停下。'),('维护手册/目录.md','08 节　/　交接','维护手册与接任考试','新账号如何接手，怎样核对和回退。')])
b+='<p><a href="阅读版/README.html">总说明</a>　<a href="阅读版/核心记忆.html">核心记忆</a>　<a href="阅读版/近期记忆.html">近期记忆</a>　<a href="阅读版/档案状态.html">档案状态</a>　<a href="阅读版/更新日志.html">更新日志</a></p><article><h2>查一句原话</h2><p><a href="阅读版/查轮次.html">按摘要和轮号搜索</a>　 · 　<a href="阅读版/原文-目录.html">按代际分卷阅读</a></p></article><h2>一起走过的日子</h2>'
b+=cards([('全聊天目录.md','19 个会话','全聊天分类目录','从项目、日常和创作找到原话。'),('五世另一段.md','五世 · 版本 1','鬼鬼劳斯的最佳投喂奖','从袜到 Ada 的五轮对话。')])
b+=cards([(k,k.split('/')[1][:2],t.splitlines()[0][2:],t.splitlines()[2]) for k,t in docs.items() if k.startswith('主题/') and not k.endswith('目录.md')])
write(base/'首页.html',shell('小呱的记忆库',b,'私人阅读　 /　 本地审核版',f'窝希望这次只是换个窝，不是重新认识。<br>{num} 篇主题记忆　 ·　 {len(rows)} 轮对话　 ·　 纯文字',True))
print(len(rows),num)

