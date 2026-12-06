import {readFile,mkdir,writeFile,readdir} from "node:fs/promises";
import {isIP} from "node:net";
import {createHash} from "node:crypto";
import {resolve} from "node:path";

function parse(s, source, item) {
 const rows=new Set(), stats={exactWidened:0,exactSkipped:0,unsupported:0,excluded:0,telemetry:0,markers:0};
 function put(kind, raw, exact=false) {
   let value=raw.trim().toLowerCase().replace(/\.$/,"");
   if (/sukk4w\.skk\.moe$|5ukk4w\.skk\.moe$/.test(value)){stats.markers++;return}
   if(kind===2){
     if(!/^[a-z0-9_](?:[a-z0-9_.-]*[a-z0-9_])?$/.test(value)||value.includes("..")||(!value.includes(".")&&!item.allowSingle)){stats.unsupported++;return}
     if(exact){if(!item.widen){stats.exactSkipped++;return}stats.exactWidened++}
   }else if(kind===0||kind===1){
     const [ip,prefix,...rest]=value.split("/");
     if(rest.length||prefix===undefined||!/^\d+$/.test(prefix)||Number(prefix)>(kind===0?32:128)||Number(prefix)<0){stats.unsupported++;return}
     if(kind===0){if(!/^\d{1,3}(?:\.\d{1,3}){3}$/.test(ip)||ip.split(".").some(p=>Number(p)>255)){stats.unsupported++;return}}
     else if(!/^[0-9a-f:]+$/.test(ip)||!ip.includes(":")){stats.unsupported++;return}
   }
   if((item.exclude||[]).some(e=>value===e||value.endsWith("."+e))){stats.excluded++;return}
   rows.add(kind+", "+value);
 }
 for(let raw of s.split(/\r?\n/)){
   let line=raw.trim();
   if(!line||line.startsWith("#")||line.startsWith("//")||line==="payload:")continue;
   if(source.format==="yaml"){
     if(!line.startsWith("- ")){stats.unsupported++;continue}
     line=line.slice(2).trim().replace(/^['"]|['"]$/g,"");
     if(line.includes("/")&&/^[0-9a-f:.]+\/\d+$/i.test(line)){put(line.includes(":")?1:0,line);continue}
     if(line.startsWith("+."))put(2,line.slice(2));
     else if(line.startsWith("*." )||line.startsWith(".")){stats.unsupported++}
     else put(2,line,true);
   }else if(source.format==="arrs"){
     if(/^\d,\s*/.test(line)){
       const kind=Number(line[0]),value=line.slice(2).trim();
       if(kind===0||kind===1||kind===2)put(kind,value);
       else if(kind===3&&value)rows.add("3, "+value.toLowerCase());
       else stats.unsupported++;
     }
   }else if(source.format==="domainset"){
     if(line.startsWith("."))put(2,line.slice(1));
     else if(line.startsWith("+."))put(2,line.slice(2));
     else put(2,line,true);
   }else if(source.format==="v2"){
     if(/\s@telemetry\b/.test(line)){stats.telemetry++;continue}
     line=line.split(/\s+#/)[0].split(/\s+@/)[0].trim();
     if(line.startsWith("full:"))put(2,line.slice(5),true);
     else if(line.startsWith("domain:"))put(2,line.slice(7));
     else if(line.includes(":"))stats.unsupported++;
     else put(2,line);
   }else if(source.format==="classical"){
     line=line.split(/\s+#/)[0];
     const [t,val,...rest]=line.split(",").map(x=>x.trim());
     if(!val){stats.unsupported++;continue}
     if(t==="DOMAIN-SUFFIX")put(2,val);
     else if(t==="DOMAIN")put(2,val,true);
     else if(t==="IP-CIDR"||t==="IP-CIDR6"){if(rest.some(x=>x.toLowerCase()==="no-resolve")&&item.policy==="REJECT"){stats.unsupported++;continue}put(t==="IP-CIDR"?0:1,val)}
     else stats.unsupported++;
   }else if(source.format==="manual")put(2,line);
   else throw Error("Unknown format "+source.format);
 }
 return {rows,stats};
}

function compile(item, inputs){
 const all=new Set(), reports=[];
 for(let i=0;i<inputs.length;i++){
   const {rows,stats}=parse(inputs[i],item.sources[i],item);
   if(rows.size===0&&!item.allowEmptySource)throw Error(item.id+" empty source "+(item.sources[i].path||item.sources[i].url||"manual"));
   for(const row of rows)all.add(row);
   reports.push({...stats,accepted:rows.size,source:item.sources[i].origin||item.sources[i].url,path:item.sources[i].path||null});
 }
 for(const value of item.add||[])all.add("2, "+value);
 if(all.size===0&&!item.allowEmptySource)throw Error(item.id+" invalid count "+all.size);
 return {item,all,reports};
}

function finalize(compiled){
 const byId=new Map(compiled.map(c=>[c.item.id,c.item]));
 const index=new Map(),duplicates=[],conflicts=[],byPair={};
 let duplicateCount=0,conflictCount=0;
 function tally(key){byPair[key]=(byPair[key]||0)+1}
 for(const c of compiled)for(const row of c.all){
   const old=index.get(row);
   if(!old)index.set(row,c.item.id);
   else if(Array.isArray(old))old.push(c.item.id);
   else index.set(row,[old,c.item.id]);
 }
 for(const [row,ids] of index)if(Array.isArray(ids)){
   duplicateCount++;if(duplicates.length<2000)duplicates.push({row,ids});
   for(let i=0;i<ids.length;i++)for(let j=i+1;j<ids.length;j++)tally("duplicate: "+[ids[i],ids[j]].sort().join(" / "));
 }
 for(const c of compiled)for(const row of c.all){
   if(!row.startsWith("2, "))continue;
   let domain=row.slice(3);
   while(domain.includes(".")){
     domain=domain.slice(domain.indexOf(".")+1);
     const matches=index.get("2, "+domain);
     if(!matches)continue;
     for(const other of Array.isArray(matches)?matches:[matches]){
       if(other===c.item.id||byId.get(other).policy===c.item.policy)continue;
       conflictCount++;tally("suffix: "+c.item.id+" / "+other);
       if(conflicts.length<2000)conflicts.push({narrow:c.item.id,domain:row.slice(3),broad:other,suffix:domain});
     }
   }
 }
 return {duplicateCount,conflictCount,byPair,duplicates,conflicts,samplesLimitedTo:2000,scope:"Exact-pattern duplicates and cross-policy domain-suffix overlaps."};
}

function splitSet(c){
 const sorted=[...c.all].sort(),limit=100000;
 if(sorted.length<=limit)return [c];
 const result=[],parts=Math.ceil(sorted.length/limit);
 for(let i=0;i<sorted.length;i+=limit){
   const part=i/limit+1,id=part===1?c.item.id:c.item.id+"-"+part;
   result.push({item:{...c.item,id,parent:c.item.id,part,parts,description:c.item.description+"（分片 "+part+"/"+parts+"；完整集合须导入所有分片）"},all:new Set(sorted.slice(i,i+limit)),reports:c.reports});
 }
 return result;
}

function ruleFile(c){
 const route=c.item.policy==="DIRECT"?1:0;
 return ["# NAME: "+c.item.id,"# DESCRIPTION: "+c.item.description,"# RULES: "+c.all.size,"# RECOMMENDED: "+c.item.policy,...c.reports.map(x=>"# SOURCE: "+x.source+"; accepted="+x.accepted+"; widened="+x.exactWidened+"; exact skipped="+x.exactSkipped+"; unsupported="+x.unsupported+"; excluded="+x.excluded+"; telemetry="+x.telemetry+"; marker="+x.markers),"name = "+c.item.id,"routing = "+route,"",...[...c.all].sort(),""].join("\n");
}

function selftest(){
 const t={id:"T",policy:"DIRECT",sources:[{format:"yaml",origin:"fixture"}]};
 const c=compile(t,["payload:\n - +.example.com\n - api.example.com\n - +.7h15.rul353t.1s.m4d3.by.sukk4w.skk.moe\n - 10.0.0.0/8"]);
 if(c.all.size!==2||!c.all.has("2, example.com")||!c.all.has("0, 10.0.0.0/8")||c.reports[0].exactSkipped!==1||c.reports[0].markers!==1)throw Error("yaml test failed");
 const x=parse("DOMAIN-SUFFIX,example.com\nDOMAIN,api.example.com\nDOMAIN-KEYWORD,example\nIP-CIDR6,2001:db8::/32",{format:"classical"},{widen:true});
 if(x.rows.size!==3||x.stats.exactWidened!==1||x.stats.unsupported!==1)throw Error("classical test failed");
 const d=parse(".ads.example.com\nexact.example.com",{format:"domainset"},{});
 if(d.rows.size!==1||!d.rows.has("2, ads.example.com")||d.stats.exactSkipped!==1)throw Error("domainset test failed");
 const y=parse("example.com\nfull:api.example.com @telemetry\ninclude:other\nregexp:foo",{format:"v2"},{widen:true});
 if(y.rows.size!==1||y.stats.telemetry!==1||y.stats.unsupported!==2)throw Error("v2 test failed");
 const a={item:{id:"a",policy:"DIRECT"},all:new Set(["2, example.com"])},b={item:{id:"b",policy:"PROXY"},all:new Set(["2, api.example.com"])};
 if(finalize([a,b]).conflictCount!==1)throw Error("conflict test failed");
 const big={item:{id:"Big",description:"test"},all:new Set(Array.from({length:100001},(_,i)=>"2, "+i+".example")),reports:[]};
 const parts=splitSet(big);if(parts.length!==2||parts[0].all.size!==100000||parts[1].all.size!==1||parts[1].item.id!=="Big-2")throw Error("split test failed");
 return true;
}

selftest();
if(process.argv.includes("--test")){ console.log("Converter self-tests passed");process.exit(0); }
const root=resolve(import.meta.dirname,"..");
const target=resolve(process.argv[2]||"Anywhere/dist");
const config=JSON.parse(await readFile(resolve(root,"Anywhere/catalog.json"),"utf8"));
const files=(await readdir(resolve(root,"Mihomo/Provider"))).filter(x=>/^skk-.*\.yaml$/.test(x)).sort();
const grouped=new Map(),unavailable=[];
for(const file of files){
 const stem=file.slice(4,-5).replace(/@ip$/,"");
 if(config.exclude.includes(stem)||config.excludePrefixes.some(prefix=>stem.startsWith(prefix)))continue;
 const group=config.merge[stem]||stem;
 if(!grouped.has(group))grouped.set(group,[]);
 grouped.get(group).push({path:"Mihomo/Provider/"+file,format:"yaml",origin:"https://ruleset.skk.moe/ (Code/skk_ruleset.py → "+file+")"});
}
for(const k of ["apple_cdn","microsoft_cdn","domestic","telegram"])if(!grouped.has(k))throw Error("Missing SKK provider "+k);
const catalog=[...grouped].map(([stem,sources])=>{
 const [group,policy,description,optional]=config.metadata[stem]||["Sukka 其他","OPTIONAL","Sukka 原始分类："+stem,true];
 return {id:config.names[stem]||stem,group,policy,description,optional,sources,widen:true,allowSingle:stem==="lan",allowEmptySource:true,family:"Sukka",upstreamName:stem};
}).concat(config.supplements.map(x=>({...x,family:"原 Hub"})));
async function load(source){
 if(source.values)return source.values.join("\n");
 if(source.path)return readFile(resolve(root,source.path),"utf8");
 let last;
 for(let i=0;i<3;i++){
   try{const response=await fetch(source.url,{signal:AbortSignal.timeout(45000),headers:{"User-Agent":"private-proxy-anywhere/1"}});
   if(!response.ok)throw Error("HTTP "+response.status);
   const body=await response.text();
   if(body.length>15000000)throw Error("source too large");
   return body;
   }catch(e){last=e;await new Promise(r=>setTimeout(r,1000*(i+1)));}
 }
 throw Error(source.url+": "+last);
}
const compiled=[];
for(const item of catalog){
 const inputs=await Promise.all(item.sources.map(load));
 const c=compile(item,inputs);
 if(!c.all.size){unavailable.push({id:item.id,reason:"兼容路由条目：0"});continue;}
 for(let i=0;i<inputs.length;i++)c.reports[i].sha256=createHash("sha256").update(inputs[i]).digest("hex");
 for(const row of c.all)if(/^[01], /.test(row)){const [ip,prefix]=row.slice(3).split("/");if(isIP(ip)!==(row[0]==="0"?4:6))throw Error(item.id+" invalid IP "+row);}
 compiled.push(c);
}
const audit=finalize(compiled);
for(const c of compiled){if(c.item.policy==="REJECT"||/^(?:reject|stream(?:ing)?)(?:$|[-_])/i.test(c.item.upstreamName||c.item.id)||c.item.upstreamName==="ai")throw Error("Excluded category: "+c.item.id);if(!c.all.size||(c.item.external&&c.all.size>100000))throw Error("Bad rule count: "+c.item.id);}
await mkdir(resolve(target,"Rules"),{recursive:true});
const rows=[];
for(const original of compiled){
 if(original.item.external){
   rows.push({...original.item,count:original.all.size,reports:original.reports,sha256:original.reports[0].sha256,countNote:"构建时统计；订阅由上游持续维护。"});
   continue;
 }
 for(const c of splitSet(original)){
   const body=ruleFile(c);
   await writeFile(resolve(target,"Rules",c.item.id+".arrs"),body);
   rows.push({...c.item,count:c.all.size,reports:c.reports,sha256:createHash("sha256").update(body).digest("hex")});
 }
}
await writeFile(resolve(target,"unavailable.json"),JSON.stringify({excluded:config.exclude,excludedPrefixes:config.excludePrefixes,unavailable},null,2)+"\n");
await writeFile(resolve(target,"catalog.json"),JSON.stringify(rows,null,2)+"\n");
await writeFile(resolve(target,"audit.json"),JSON.stringify(audit,null,2)+"\n");
const rawBase="https://raw.githubusercontent.com/reddishJade/private_proxy/anywhere-published/Rules/";
const recommendations=[["基础直连",["LAN","ChinaDomain","ChinaIP","direct","domestic_cdn"]],["Apple 与 Microsoft",["AppleCN","AppleCDN","AppleServices","MicrosoftCDN","OneDrive"]],["AI 专项",["ChatGPT","Claude","Gemini","Grok","Muse","AppleIntelligence"]],["开发、通信与视频",["GitHub","Telegram","YouTube"]]];
const overrides={"AppleServices":"DIRECT（按需）","OneDrive":"直连优先","Grok":"直连优先","AppleIntelligence":"PROXY（按需）","Muse":"PROXY（按需）"};
function markdownTable(items,withCount=false){
 const header=withCount?"| 规则 | 策略 | 条数 | 订阅 | 导入地址 |\n| --- | --- | ---: | --- | --- |":"| 规则 | 策略 | 订阅 | 导入地址 |\n| --- | --- | --- | --- |";
 return header+"\n"+items.map(x=>{
 const url=x.external?x.url:rawBase+x.id+".arrs";
 const policy=overrides[x.id]|| (x.policy==="OPTIONAL"?"按需":x.policy);
 return "| "+x.id+" | "+policy+" | "+(withCount?x.count.toLocaleString("en-US")+" | ":"")+"[订阅]("+url+") | `anywhere://add-rule-set?link="+url+"` |";
 }).join("\n")+"\n";
}
const rank=new Map(recommendations.flatMap(([title,ids],i)=>ids.map((id,j)=>[id,i*100+j])));
const selected=rows.filter(x=>rank.has(x.parent||x.id)).sort((a,b)=>rank.get(a.parent||a.id)-rank.get(b.parent||b.id)||(a.part||0)-(b.part||0));
const rest=rows.filter(x=>!rank.has(x.parent||x.id));
const doc=["# Anywhere · 规则目录","","复制订阅链接至 Anywhere Routing，或复制导入地址至 Safari 地址栏。","", "## 推荐规则",""];
for(const [title,ids] of recommendations){
 const group=selected.filter(x=>ids.includes(x.parent||x.id));
 if(group.length)doc.push("### "+title,"",markdownTable(group,true));
}
if(rest.length)doc.push("## 其他规则","",markdownTable(rest,true));
doc.push("[配置说明](https://github.com/reddishJade/private_proxy/blob/main/Anywhere/README.md) · [规则来源](catalog.json) · [规则审计](audit.json)","");
await writeFile(resolve(target,"README.md"),doc.join("\n"));
console.log("Built",rows.length,"sets; duplicate patterns:",audit.duplicateCount,"cross-policy suffix overlaps:",audit.conflictCount);
