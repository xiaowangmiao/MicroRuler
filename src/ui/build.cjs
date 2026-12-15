const fs=require('node:fs')
const esbuild=require('esbuild')
const path=require('node:path')
const proj=__dirname
const out=process.argv[2]||path.join(proj,'..','index.html')
const js=esbuild.buildSync({entryPoints:[path.join(proj,'app.jsx')],jsx:'automatic',write:false,target:'chrome117',platform:'browser',bundle:true,minify:true,legalComments:'inline',define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text
const html='<!DOCTYPE html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta http-equiv="Content-Security-Policy" content="default-src \'none\'; style-src \'unsafe-inline\'; script-src \'unsafe-inline\' \'unsafe-eval\'; img-src data: blob:; connect-src \'none\'; worker-src blob:; font-src data:"><title>微尺</title><style>'+fs.readFileSync(path.join(proj,'output.css'),'utf8')+'</style></head><body><div id="root"></div><script>window.faults=[];window.addEventListener("error",e=>window.faults.push(e.message));window.addEventListener("unhandledrejection",e=>window.faults.push(String(e.reason)))</script><script>'+js.replace(/<\/script/gi,'<\\/script')+'</script></body></html>'
const bundle=html.replace('</style>',()=>fs.readFileSync(path.join(proj,'chrome.css'),'utf8')+'</style>')
fs.writeFileSync(out,bundle)
console.log('UI bundle',Buffer.byteLength(bundle))

