// Test logiki edycji: node test-logika.js
const fs=require('fs'),vm=require('vm'),assert=require('assert');
const html=fs.readFileSync(__dirname+'/index.html','utf8');
const m=/\/\/LOGIKA-START([\s\S]*?)\/\/LOGIKA-END/.exec(html);
const ctx={};vm.createContext(ctx);vm.runInContext(m[1]+';this.L={nowyId,normalizuj,ruchGranicy,podziel,usun,wklej,zamien,kopiuj,rnd,zrInit,czasWidea,rozetnijZr,srcInit,srcNowe,trim,naDziure,wstawDziure,sprzatnij,dodajNotatke,edytujNotatke,przesunNotatke,usunNotatke,histCommit,histUndo,histRedo}',ctx);
const L=ctx.L;
// sprawdz skladnie glownego skryptu
const main=html.split('<script>')[2].split('</script>')[0];new vm.Script(main);
const D=JSON.parse(fs.readFileSync(process.argv[2]||'sceny.json','utf8'));
const mk=()=>L.kopiuj(D.sceny);
const ciagla=(sc,dl)=>{assert.strictEqual(sc[0].t0,0);assert.strictEqual(sc[sc.length-1].t1,dl);
 sc.forEach((s,i)=>{assert(s.t1-s.t0>=0.5-1e-9,'za krotka '+s.id);if(i)assert.strictEqual(s.t0,sc[i-1].t1,'dziura '+s.id)});
 assert.strictEqual(new Set(sc.map(s=>s.id)).size,sc.length,'id')};
let sc=mk();assert(L.normalizuj(sc,D.dlugosc));ciagla(sc,D.dlugosc);assert(!L.normalizuj(sc,D.dlugosc));
const n0=sc.length;const idxFree=sc.findIndex(s=>!s.zablokowana&&s.typ==='gen');
const s=sc[idxFree],mid=L.rnd((s.t0+s.t1)/2);
// podzial
let r=L.podziel(sc,idxFree,mid);assert(r.ok);assert.strictEqual(sc.length,n0+1);ciagla(sc,D.dlugosc);assert.strictEqual(sc[idxFree+1].obraz,s.obraz);
assert(L.podziel(sc,idxFree,sc[idxFree].t0+0.1).blad);
assert(L.podziel(sc,sc.findIndex(x=>x.zablokowana),1).blad);
// granica
r=L.ruchGranicy(sc,idxFree,sc[idxFree].t0+0.1);assert(r.ok);assert.strictEqual(sc[idxFree].t1,L.rnd(sc[idxFree].t0+0.5));ciagla(sc,D.dlugosc);
// usuwanie
const idDel=sc[idxFree+1].id,t1=sc[idxFree+1].t1;r=L.usun(sc,idxFree+1);assert(r.ok);assert.strictEqual(sc[idxFree].t1,t1);ciagla(sc,D.dlugosc);assert(!sc.some(x=>x.id===idDel));
assert(L.usun(sc,sc.findIndex(x=>x.zablokowana)).blad);
// zamiana
const f=sc.map((x,i)=>i).filter(i=>!sc[i].zablokowana&&i>0&&i<sc.length-1);
const a=f[0],b=f.find(i=>i>a&&sc.slice(a+1,i).every(x=>!x.zablokowana));
const ida=sc[a].id,idb=sc[b].id,span=[sc[a].t0,sc[b].t1];
r=L.zamien(sc,a,b);assert(r.ok,r.blad);ciagla(sc,D.dlugosc);assert.strictEqual(sc[a].id,idb);assert.strictEqual(sc[b].id,ida);assert.deepStrictEqual([sc[a].t0,sc[b].t1],span);
// wklej
const cp=L.kopiuj(sc[a]);const n1=sc.length;const j=sc.findIndex(x=>!x.zablokowana&&x.t1-x.t0>4);
r=L.wklej(sc,cp,L.rnd(sc[j].t0+1.2));assert(r.ok);ciagla(sc,D.dlugosc);assert(sc.length>n1);
r=L.wklej(sc,cp,sc.find(x=>x.zablokowana).t0+0.2);assert(r.blad);
for(let k=0;k<50;k++){const q=Math.random()*D.dlugosc;const c=L.wklej(sc,cp,q);ciagla(sc,D.dlugosc);}
// losowy test
const R=Math.random;sc=mk();L.normalizuj(sc,D.dlugosc);
for(let k=0;k<3000;k++){const i=Math.floor(R()*sc.length),t=R()*D.dlugosc,o=Math.floor(R()*5);
 if(o==0)L.podziel(sc,i,t);else if(o==1)L.usun(sc,i);else if(o==2)L.zamien(sc,i,Math.floor(R()*sc.length));else if(o==3)L.ruchGranicy(sc,i,t);else L.wklej(sc,sc[Math.floor(R()*sc.length)],t);
 ciagla(sc,D.dlugosc);}
// locki nietkniete
const lk=D.sceny.filter(x=>x.zablokowana).length;console.log('OK; zablokowane po losowaniu:',sc.filter(x=>x.zablokowana).length,'/',lk,'scen koncowo:',sc.length);

// ---- mapowanie T -> czas wideo (zr)
{
 const F=25,mk2=()=>{const q=L.kopiuj(D.sceny);q.forEach(x=>x.zablokowana=false);L.normalizuj(q,D.dlugosc);L.zrInit(q,true);return q};
 const near=(x,y)=>assert(Math.abs(x-y)<1e-6,x+' != '+y);
 let q=mk2();
 // stan bazowy: wideo = czas piosenki
 for(const t of [0,5,20.3,100,295.9])near(L.czasWidea(q,t,F).cel,t);
 // zamiana dwoch sasiednich scen o roznej dlugosci
 const i=q.findIndex((x,k)=>k>0&&k<q.length-1&&q[k+1].t1-q[k+1].t0!==x.t1-x.t0);
 const A=L.kopiuj(q[i]),B=L.kopiuj(q[i+1]);
 assert(L.zamien(q,i,i+1).ok);
 near(L.czasWidea(q,q[i].t0+0.2,F).cel,B.t0+0.2);          // w miejscu pierwszej gra druga
 near(L.czasWidea(q,q[i+1].t0+0.2,F).cel,A.t0+0.2);
 // skrocenie: zr zostaje, zrodlo rozciaga sie na nowa dlugosc (szybciej)
 const tp=x=>(x.zr.b-x.zr.a)/(x.t1-x.t0);
 q=mk2();const k=10,z0=L.kopiuj(q[k].zr);
 L.ruchGranicy(q,k,q[k].t0+1);
 assert.deepStrictEqual(q[k].zr,z0);near(L.czasWidea(q,q[k].t0+0.5,F).cel,z0.a+0.5*tp(q[k]));assert(tp(q[k])>1);near(L.czasWidea(q,q[k].t0+0.5,F).tempo,tp(q[k]));
 // przesuniecie t0 nastepnej: gra od jej zr.a
 near(L.czasWidea(q,q[k+1].t0+0.1,F).cel,q[k+1].zr.a+0.1*tp(q[k+1]));
 // wydluzenie: po koncu zr ostatnia klatka
 q=mk2();const e=10,zb=q[e].zr.b;L.ruchGranicy(q,e,q[e].t1+1);
 assert(L.czasWidea(q,q[e].t1-0.01,F).cel<=zb-1/F+1e-9);assert(tp(q[e])<1);near(L.czasWidea(q,q[e].t0+0.1,F).cel,q[e].zr.a+0.1*tp(q[e]));
 // podzial: dwie polowki ciagle w zrodle
 q=mk2();const p=10,o=L.kopiuj(q[p]),tm=L.rnd(o.t0+(o.t1-o.t0)/3);
 L.podziel(q,p,tm);
 near(q[p].zr.a,o.zr.a);near(q[p].zr.b,o.zr.a+(tm-o.t0));near(q[p+1].zr.a,o.zr.a+(tm-o.t0));near(q[p+1].zr.b,o.zr.b);
 near(L.czasWidea(q,tm+0.3,F).cel,o.t0+(tm-o.t0)+0.3);
 // wklejenie: kopia gra z zr zrodla
 q=mk2();const src=L.kopiuj(q[3]);const j2=q.findIndex(x=>x.t1-x.t0>4&&x.t0>100);
 const tt=L.rnd(q[j2].t0+1.2);const r2=L.wklej(q,src,tt);assert(r2.ok);
 const ni=q.findIndex(x=>x.id===r2.id);assert.deepStrictEqual(q[ni].zr,src.zr);
 near(L.czasWidea(q,q[ni].t0+0.2,F).cel,src.zr.a+0.2*tp(q[ni]));
 // ... a reszta po wklejeniu nadal z wlasnego zrodla (prawy kawalek)
 const rt=q[ni+1];if(rt&&rt.zr)near(L.czasWidea(q,rt.t0+0.1,F).cel,rt.zr.a+0.1*tp(rt));
 // usuniecie: sasiad rozciagniety, nastepne nietkniete
 q=mk2();const d=10,nx=L.kopiuj(q[d+1]);L.usun(q,d);
 near(L.czasWidea(q,nx.t0+0.1,F).cel,nx.t0+0.1);
 // losowo: cel zawsze w [zr.a, max(zr.a,zr.b-1/F)]
 q=mk2();for(let n=0;n<2000;n++){const a=Math.floor(Math.random()*q.length),t=Math.random()*D.dlugosc,o=Math.floor(Math.random()*5);
  if(o==0)L.podziel(q,a,t);else if(o==1)L.usun(q,a);else if(o==2)L.zamien(q,a,Math.floor(Math.random()*q.length));else if(o==3)L.ruchGranicy(q,a,t);else L.wklej(q,q[Math.floor(Math.random()*q.length)],t);
  const w=L.czasWidea(q,Math.random()*D.dlugosc,F),z=q[w.i].zr;assert(w.cel>=z.a-1e-9&&w.cel<=Math.max(z.a,z.b-1/F)+1e-9);assert(z.b>=z.a-1e-9);}
 console.log('OK zr');
}

// ---- dziury
{
 const F=25,DLg=D.dlugosc,mk3=()=>{const q=L.kopiuj(D.sceny);q.forEach(x=>x.zablokowana=false);L.normalizuj(q,DLg);L.zrInit(q,true);return q};
 const ok=q=>{assert.strictEqual(q[0].t0,0);assert.strictEqual(q[q.length-1].t1,DLg);
  q.forEach((x,i)=>{if(i)assert.strictEqual(x.t0,q[i-1].t1,'dziura w osi '+x.id);
   assert(x.t1-x.t0>=(x.typ==='dziura'?0.05:0.5)-1e-9,'za krotka '+x.id+' '+x.typ+' '+(x.t1-x.t0));
   if(i&&x.typ==='dziura')assert.notStrictEqual(q[i-1].typ,'dziura','sasiednie dziury')});
  assert.strictEqual(new Set(q.map(x=>x.id)).size,q.length,'id')};
 let q=mk3();const g=10,A=L.kopiuj(q[g]),B=L.kopiuj(q[g+1]),n0=q.length;
 // trim w lewo (domyslnie): dziura po prawej A, B nietkniete
 let r=L.trim(q,g,A.t1-1.0,false);assert(r.ok&&r.dziura);ok(q);assert.strictEqual(q.length,n0+1);
 assert.strictEqual(q[g+1].typ,'dziura');assert.strictEqual(q[g+1].t0,L.rnd(A.t1-1));assert.strictEqual(q[g+1].t1,A.t1);assert.strictEqual(q[g+2].t0,B.t0);
 // dalszy trim w lewo: dziura sie powieksza (granica A|dziura)
 r=L.trim(q,g,q[g].t1-0.5,false);ok(q);assert.strictEqual(q.length,n0+1);assert.strictEqual(q[g+1].t0,L.rnd(A.t1-1.5));
 // krawedz sceny na dziure ja zmniejsza, a gdy <0.05 znika
 r=L.trim(q,g,A.t1-0.3,false);ok(q);assert.strictEqual(q.length,n0+1);
 r=L.trim(q,g,A.t1-0.01,false);ok(q);
 r=L.trim(q,g,A.t1,false);ok(q);assert.strictEqual(q.length,n0);assert.strictEqual(q[g].t1,A.t1);
 // opoznienie poczatku nastepnej
 q=mk3();r=L.trim(q,g,A.t1+1.0,false);ok(q);assert(r.dziura);assert.strictEqual(q[g].t1,A.t1);assert.strictEqual(q[g+1].typ,'dziura');assert.strictEqual(q[g+2].t0,L.rnd(A.t1+1));assert.strictEqual(q[g+2].t1,B.t1);
 // ripple (Shift): bez dziury
 q=mk3();r=L.trim(q,g,A.t1-1.0,true);ok(q);assert.strictEqual(q.length,n0);assert.strictEqual(q[g].t1,L.rnd(A.t1-1));
 // delete -> dziura (sasiedzi nietkniete), uwaga zachowana
 q=mk3();q[g].uwaga='x';r=L.naDziure(q,g);assert(r.ok);ok(q);assert.strictEqual(q.length,n0);assert.strictEqual(q[g].typ,'dziura');assert.strictEqual(q[g].uwaga,'x');assert.strictEqual(q[g-1].t1,A.t0);assert.strictEqual(q[g+1].t0,A.t1);assert(!q[g].zr);
 // dwie sasiednie -> jedna dziura
 r=L.naDziure(q,g+1);ok(q);assert.strictEqual(q.length,n0-1);assert.strictEqual(q[g].t0,A.t0);assert.strictEqual(q[g].t1,B.t1);
 // usuniecie dziury: poprzednia sie wydluza
 const tt=q[g].t1;r=L.usun(q,g);assert(r.ok);ok(q);assert.strictEqual(q[g-1].t1,tt);
 // wstaw dziure: tnie scene, 2 s
 q=mk3();const j=q.findIndex(x=>x.t1-x.t0>6&&x.typ==='gen'),s0=L.kopiuj(q[j]);
 r=L.wstawDziure(q,L.rnd(s0.t0+2),2);assert(r.ok);ok(q);assert.strictEqual(q[j+1].typ,'dziura');assert.strictEqual(q[j+1].t1-q[j+1].t0,2);assert.strictEqual(q[j].t1,L.rnd(s0.t0+2));assert.strictEqual(q[j+2].t1,s0.t1);
 assert(L.wstawDziure(q,q[j+1].t0+0.5,2).blad);
 // czasWidea w dziurze
 assert(L.czasWidea(q,q[j+1].t0+0.1,F).dziura);
 // losowo, w tym 3000 operacji
 q=mk3();const R=Math.random;
 for(let k=0;k<3000;k++){const a=Math.floor(R()*q.length),t=R()*DLg,o=Math.floor(R()*10);
  if(o==0)L.podziel(q,a,t);else if(o==1)L.usun(q,a);else if(o==2)L.zamien(q,a,Math.floor(R()*q.length));
  else if(o==3||o==4)L.trim(q,a,t,false);else if(o==5)L.trim(q,a,t,true);else if(o==6)L.naDziure(q,a);else if(o==7)L.wstawDziure(q,t,2);
  else L.wklej(q,q[Math.floor(R()*q.length)],t);
  ok(q);const w=L.czasWidea(q,R()*DLg,F);if(!w.dziura){const z=q[w.i].zr;assert(z&&w.cel>=z.a-1e-9)}}
 console.log('OK dziury, koncowo scen',q.length,'dziur',q.filter(x=>x.typ==='dziura').length);
}

// ---- notatki + wspolna historia
{
 const DLg=D.dlugosc;let sc2=L.kopiuj(D.sceny);L.normalizuj(sc2,DLg);let N=[];
 const h={undo:[],redo:[],cur:''};const snap=()=>JSON.stringify([sc2,N]);h.cur=snap();
 const com=()=>L.histCommit(h,snap());
 const restore=str=>{const q=JSON.parse(str);sc2=q[0];N=q[1]};
 const a=L.dodajNotatke(N,12,'tu animacja',DLg);com();
 const b=L.dodajNotatke(N,14,'tu cos sie ma stac',DLg);com();
 assert.deepStrictEqual(N.map(x=>x.t),[12,14]);assert.notStrictEqual(a.id,b.id);
 L.dodajNotatke(N,5,'wczesna',DLg);com();assert.deepStrictEqual(N.map(x=>x.t),[5,12,14]);
 assert(L.edytujNotatke(N,a.id,'zmiana').ok);com();assert.strictEqual(N.find(x=>x.id===a.id).tekst,'zmiana');
 L.przesunNotatke(N,a.id,15.5,DLg);com();assert.deepStrictEqual(N.map(x=>x.t),[5,14,15.5]);
 L.przesunNotatke(N,a.id,9999,DLg);assert.strictEqual(N.find(x=>x.id===a.id).t,DLg);L.przesunNotatke(N,a.id,15.5,DLg);
 // operacje na scenach nie ruszaja notatek
 const before=JSON.stringify(N);L.naDziure(sc2,10);L.trim(sc2,12,sc2[12].t1-1,false);L.wstawDziure(sc2,100,2);com();assert.strictEqual(JSON.stringify(N),before);
 // usuniecie
 assert(L.usunNotatke(N,b.id).ok);com();assert.strictEqual(N.length,2);assert(L.usunNotatke(N,'nie ma').blad);
 // undo/redo przez wszystkie kroki (sceny + notatki w jednej historii)
 const stany=[];let n=0;while(true){const r=L.histUndo(h);if(r===null)break;stany.push(r);restore(r);n++}
 assert.strictEqual(N.length,0);assert.strictEqual(JSON.stringify(sc2),JSON.stringify((()=>{const q=L.kopiuj(D.sceny);L.normalizuj(q,DLg);return q})()));
 while(true){const r=L.histRedo(h);if(r===null)break;restore(r)}
 assert.deepStrictEqual(N.map(x=>x.t),[5,15.5]);assert.strictEqual(L.histRedo(h),null);
 assert(sc2.some(x=>x.typ==='dziura'));
 // commit po cofnieciu kasuje redo
 L.histUndo(h);restore(h.cur);L.dodajNotatke(N,1,'x',DLg);com();assert.strictEqual(h.redo.length,0);
 console.log('OK notatki, krokow undo',n);
}

// ---- src (zrodlo dla silnika): idzie krok w krok z zr, nie zeruje sie przy nowym proxy
{
 const F=25,DLg=D.dlugosc,R=Math.random,jr=(x,y)=>assert.strictEqual(JSON.stringify(x),JSON.stringify(y));
 const mk4=()=>{const q=L.kopiuj(D.sceny);q.forEach(x=>{x.zablokowana=false;delete x.src;});L.normalizuj(q,DLg);L.zrInit(q,true);L.srcInit(q);return q};
 const silnik=(q,T)=>{let i=q.findIndex(s=>T>=s.t0&&T<s.t1);if(i<0)i=q.length-1;const s=q[i];if(s.typ==='dziura')return null;
  const z=s.src,k=(z.b-z.a)/Math.max(s.t1-s.t0,1e-6);return Math.min(Math.max(z.a+(T-s.t0)*k,z.a),Math.max(z.a,z.b-1/F))};
 // migracja: plik bez src bierze je z zr (zr = czas silnika przy starym proxy)
 let q=L.kopiuj(D.sceny);q.forEach(x=>{delete x.src;});L.normalizuj(q,DLg);L.zrInit(q,true);
 q[5].zr={a:100,b:104,k:'x'};L.srcInit(q);jr(q[5].src,{a:100,b:104,oa:100,ob:104});
 // scena dopisana przez agenta (bez zr) przy tym samym proxy: oznaczona jako nowa
 {const q2=L.kopiuj(q);delete q2[7].zr;delete q2[7].src;L.srcInit(q2);L.zrInit(q2,false);assert.strictEqual(q2[7].zr.k,'nowa');jr(q2[7].src,{a:q2[7].t0,b:q2[7].t1,oa:q2[7].t0,ob:q2[7].t1});}
 // nowe proxy (zrInit reset) nie rusza src
 L.zrInit(q,true);jr(q[5].src,{a:100,b:104,oa:100,ob:104});assert.strictEqual(q[5].zr.a,q[5].t0);
 // podzial: src dzieli sie jak zr, okno ruchu kamery (oa,ob) zostaje
 q=mk4();const p=q.findIndex(x=>x.typ==='gen'&&x.t1-x.t0>3),o=L.kopiuj(q[p]),tm=L.rnd(o.t0+1.3);
 L.podziel(q,p,tm);jr([q[p].src.a,q[p].src.b,q[p+1].src.a,q[p+1].src.b],[o.src.a,o.src.a+1.3,o.src.a+1.3,o.src.b].map(L.rnd));
 jr([q[p].src.oa,q[p].src.ob,q[p+1].src.oa,q[p+1].src.ob],[o.src.oa,o.src.ob,o.src.oa,o.src.ob]);
 // nowa tresc: silnik liczy scene od zera w jej miejscu
 L.srcNowe(q[p]);jr(q[p].src,{a:q[p].t0,b:q[p].t1,oa:q[p].t0,ob:q[p].t1});
 // losowo: dopoki proxy to samo, silnik pokazuje dokladnie to co podglad
 q=mk4();
 for(let k=0;k<4000;k++){const a=Math.floor(R()*q.length),t=R()*DLg,o=Math.floor(R()*10);
  if(o==0)L.podziel(q,a,t);else if(o==1)L.usun(q,a);else if(o==2)L.zamien(q,a,Math.floor(R()*q.length));
  else if(o==3||o==4)L.trim(q,a,t,false);else if(o==5)L.trim(q,a,t,true);else if(o==6)L.naDziure(q,a);else if(o==7)L.wstawDziure(q,t,2);
  else L.wklej(q,q[Math.floor(R()*q.length)],t);
  for(const s of q){if(s.typ==='dziura'){assert(!s.src&&!s.zr,'dziura ze zrodlem '+s.id);continue;}
   assert(s.src&&s.zr,'brak zrodla '+s.id);assert(Math.abs(s.src.a-s.zr.a)<1e-9&&Math.abs(s.src.b-s.zr.b)<1e-9,'src != zr '+s.id);}
  const T=R()*DLg,w=L.czasWidea(q,T,F),e=silnik(q,T);if(w.dziura)assert.strictEqual(e,null);else assert(Math.abs(w.cel-e)<1e-9,'render != podglad przy '+T);}
 console.log('OK src (render = podglad)');
}

// ---- przeliczanie pod nowe miejsce: podzial proporcjonalny, klucz renderu, dokladna
{
 const F=25,DLg=D.dlugosc;
 const ctx2={};vm.createContext(ctx2);vm.runInContext(m[1]+';this.L={kluczRenderu,dokladna,podziel,zrInit,srcInit,czasWidea,kopiuj,normalizuj,trim}',ctx2);const M=ctx2.L;
 let q=M.kopiuj(D.sceny);q.forEach(x=>{x.zablokowana=false;delete x.src;});M.normalizuj(q,DLg);M.zrInit(q,true);M.srcInit(q);
 const i=q.findIndex(x=>x.typ==='gen'&&x.t1-x.t0>3);assert(M.dokladna(q[i]));const k0=M.kluczRenderu(q[i]);
 // skrocenie o polowe: tempo 2x, scena juz nie jest dokladna w proxy, klucz renderu sie zmienia
 const z=M.kopiuj(q[i].zr),pol=Math.round((q[i].t0+(q[i].t1-q[i].t0)/2)*1000)/1000;M.trim(q,i,pol,false);
 assert(!M.dokladna(q[i]));assert.notStrictEqual(M.kluczRenderu(q[i]),k0);
 const w=M.czasWidea(q,q[i].t0+0.5,F);assert(Math.abs(w.tempo-(z.b-z.a)/(q[i].t1-q[i].t0))<1e-9);
 // podzial sceny przyspieszonej: obie czesci zachowuja tempo i ciaglosc zrodla
 const a0=M.kopiuj(q[i]),tm=Math.round((a0.t0+0.6)*1000)/1000;M.podziel(q,i,tm);
 const t1=(q[i].zr.b-q[i].zr.a)/(q[i].t1-q[i].t0),t2=(q[i+1].zr.b-q[i+1].zr.a)/(q[i+1].t1-q[i+1].t0),t0=(a0.zr.b-a0.zr.a)/(a0.t1-a0.t0);
 assert(Math.abs(t1-t0)<1e-3&&Math.abs(t2-t0)<1e-3,'tempo po podziale '+t0+' '+t1+' '+t2);assert.strictEqual(q[i].zr.b,q[i+1].zr.a);
 console.log('OK przeliczanie (tempo, podzial, klucz renderu)');
}
