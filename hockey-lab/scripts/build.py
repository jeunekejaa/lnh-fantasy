import sys,json
src=open(sys.argv[2]).read().replace('@@VER@@','test')
live=open(sys.argv[1]).read().replace('</','<\\/')
mock=r"""<script type="application/json" id="live">"""+live+r"""</script><script>
window.PGMAP="""+open('/tmp/claude-0/ui/pg.json').read()+""";window.MOCK=JSON.parse(document.getElementById('live').textContent);window.RECAPMOCK="""+open('/tmp/claude-0/ui/recap6.json').read()+""";
const fakeGames=()=>{const out=[];for(let i=0;i<14;i++){const d=new Date(Date.UTC(2026,9,8+i*1.5));out.push({d:d.toISOString().slice(0,10),g:i%4===0?1:0,a:i%3===0?1:0,ppp:i%5===0?1:0,shp:0,sog:2+(i%3),hit:i%2,blk:1})}return out;};
const R={getUntouch:()=>JSON.stringify(window.MOCK.untouch||{}),getAppData:()=>JSON.stringify(window.MOCK),playerGames:(id)=>JSON.stringify((window.PGMAP||{})[id]||fakeGames()),codeVersion:()=>JSON.stringify({ver:'test'}),saveWatch:(l)=>JSON.stringify(l),saveOverride:()=>JSON.stringify(window.MOCK.ovr||{}),getProgress:()=>'',playerNews:()=>'[]',checkCodeFromApp:()=>JSON.stringify({updated:false,ver:'test'}),refreshFromApp:()=>JSON.stringify(window.MOCK),getWeekRecap:(p)=>JSON.stringify(Object.assign({},window.RECAPMOCK,{per:+p}))};
function mk(ok,fail){return new Proxy({},{get(_,k){if(k==='withSuccessHandler')return f=>mk(f,fail);if(k==='withFailureHandler')return f=>mk(ok,f);if(k==='withUserObject')return ()=>mk(ok,fail);return (...a)=>setTimeout(()=>{(window.CALLS=window.CALLS||[]).push(k);ok&&ok(R[k]?R[k](...a):'{}')},20);}});}
window.google={script:{run:mk(null,null)}};
</script>"""
i=src.index('</footer>')+9
open(sys.argv[3],'w').write(src[:i]+mock+src[i:])
