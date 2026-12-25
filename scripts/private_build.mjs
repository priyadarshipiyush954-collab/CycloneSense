// Produce a separate, unlinked project root. Never copy the public API functions.
import {build} from "vite";
import {mkdir,copyFile,writeFile,readFile} from "node:fs/promises";
import {join,resolve} from "node:path";
import {execFileSync} from "node:child_process";

const out=resolve(process.argv[2]);
await mkdir(out);
const sha=execFileSync("git",["rev-parse","HEAD"],{encoding:"utf8"}).trim();
process.env.RELEASE_SHA=sha;
process.env.VITE_PRIVATE_DEMO="1";
process.env.VITE_API_URL="";
await build({envFile:false,publicDir:false,build:{outDir:join(out,"dist"),emptyOutDir:false}});
const release=JSON.parse(await readFile(join(out,"dist/release.json"),"utf8"));
if(release.commitSha!==sha)throw Error("release mismatch");
await copyFile("public/coast.json",join(out,"dist/coast.json"));
await mkdir(join(out,"api"),{recursive:true});
await copyFile("server/privateGateway.mjs",join(out,"api/index.js"));
await writeFile(join(out,"package.json"),JSON.stringify({private:true,type:"module",engines:{node:"24.x"}}));
const headers=JSON.parse(await readFile("vercel.json","utf8")).headers;
for(const item of headers[0].headers){
  if(item.key==="Content-Security-Policy")
    item.value="default-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'self'; style-src 'self'; style-src-attr 'unsafe-inline'; img-src 'self' data: blob:; connect-src 'self'";
}
headers.push({source:"/api/:path*",headers:[{key:"Cache-Control",value:"private, no-store"}]});
const config={git:{deploymentEnabled:false},regions:["bom1"],headers,outputDirectory:"dist",
  rewrites:[{source:"/api/v1/:path*",destination:"/api"}]};
await writeFile(join(out,"vercel.json"),JSON.stringify(config,null,2));
