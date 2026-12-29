// Harnais en mode Strange (DUMP=/tmp/bs) : patineurs = Strange du labo (strange_ref.json, arrondi de l’app) ou repli Xavier ; mx = model d’avant ; gardiens inchangés.
const fs=require("fs");let KO=0;const D=process.env.DUMP||"/tmp/bs";const REF=JSON.parse(fs.readFileSync("/home/claude/lab/portage/strange_ref.json"));
const r2=x=>Math.round(x*100)/100;
for(const L of "ABCDEFHG"){const f=D+"_"+L+"_apres.json";if(!fs.existsSync(f))continue;const B=JSON.parse(fs.readFileSync(f)),A=JSON.parse(fs.readFileSync(D+"_"+L+"_avant.json"));
const all=s=>s.teams.flatMap(t=>t.players.map(p=>[t.team,p])).concat(s.waivers.map(p=>["W",p]));const K=([t,p])=>t+"|"+p.name+"|"+p.id;
const ia={};all(A).forEach(x=>ia[K(x)]=x[1]);let ok=0,bad=0,fb=0,fbok=0,gk=0,gkok=0,mxok=0,sk=0,nomatch=0;
all(B).forEach(x=>{const p=x[1],q=ia[K(x)];if(!q){nomatch++;return;}
 if(p.grp==="G"){gk++;if(p.model===q.model&&p.perGame===q.perGame)gkok++;return;}
 sk++; if(p.mx===q.model)mxok++;
 if(p.fb){fb++;if(p.model===q.model&&!REF[p.id])fbok++;return;}
 const v=REF[p.id]&&REF[p.id].strange; if(v!=null&&Math.abs(p.model-r2(v))<1e-9&&p.perGame===p.model&&Math.abs(p.ds-v)<=5e-4)ok++;else bad++;});
if(bad||fbok!==fb||mxok!==sk||gkok!==gk||nomatch||!ok)KO++;console.log(L,"patineurs",sk,": = Strange du labo",ok,"(écart",bad,") ; repli",fb,"(= Xavier et absents du labo :",fbok,") ; mx = model d’avant",mxok,"; gardiens",gk,"inchangés",gkok,"; sans pendant",nomatch,"; mo",JSON.stringify(B.mo), "w0", JSON.stringify(A.w0)===JSON.stringify(B.w0)?"=":"≠");}
console.log(KO?"RÉSULTAT : ÉCHEC":"RÉSULTAT : OK");process.exit(KO?1:0);
