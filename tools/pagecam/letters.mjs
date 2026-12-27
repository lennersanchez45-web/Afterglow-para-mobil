// letters.mjs OUT_DIR name=text[|small line] ...   the trailer's words in the game's own lettering, 3840x2160 on nothing; `title` is the big one
import {spawn} from 'node:child_process';import {readFile,writeFile,mkdtemp,rm} from 'node:fs/promises';import {tmpdir} from 'node:os';import {join} from 'node:path';
const[out,...list]=process.argv.slice(2),font=(await readFile('web/afterglow.ttf')).toString('base64'),tmp=await mkdtemp(join(tmpdir(),'afterglow-l-'));
const css=`@font-face{font-family:A;src:url(data:font/ttf;base64,${font})}*{margin:0}body{width:1920px;height:1080px;position:relative;font-family:A;color:#fff;background:transparent;overflow:hidden;font-style:normal}
.c{position:absolute;left:0;right:0;bottom:104px;text-align:center;font-size:50px;letter-spacing:.02em;text-transform:uppercase;text-shadow:0 2px 14px rgb(0 0 0/.55),0 0 2px rgb(0 0 0/.5)}
.u{bottom:auto;top:44px}.p{right:24%;top:38px}.c small{display:block;font-size:25px;letter-spacing:.06em;margin-top:12px;color:#ffc98a}
.t{position:absolute;left:0;right:0;top:372px;text-align:center}.t h1{display:inline-block;font:400 226px/1 A;letter-spacing:-.01em;padding:0 .12em;background:linear-gradient(176deg,#fff5e6 30%,#ffb45c 74%,#ff6a5c);-webkit-background-clip:text;color:transparent;filter:drop-shadow(0 6px 34px rgb(255 120 60/.45))}
.t small{display:block;margin-top:26px;font-size:38px;letter-spacing:.07em;text-shadow:0 2px 16px rgb(0 0 0/.7)}`;
for(const x of list){const i=x.indexOf('='),n=x.slice(0,i).replace('^',''),up=x[0]=='^'?n=='photo'?' u p':' u':'',[a,b='']=x.slice(i+1).split('|'),h=join(tmp,n+'.html');
  await writeFile(h,`<meta charset=utf-8><style>${css}</style>`+(n=='title'?`<div class=t><h1>${a}</h1><small>${b}</small></div>`:`<div class="c${up}">${a}${b?`<small>${b}</small>`:''}</div>`));
  await new Promise((ok,no)=>spawn('/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',['--headless=new','--no-first-run','--hide-scrollbars','--force-device-scale-factor=2','--window-size=1920,1080','--default-background-color=00000000',`--user-data-dir=${tmp}/p`,`--screenshot=${join(out,n+'.png')}`,'file://'+h],{stdio:'ignore'}).on('exit',c=>c?no(Error(n)):ok()))}
await rm(tmp,{recursive:true,force:true,maxRetries:5,retryDelay:200});
