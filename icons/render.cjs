// Optional maintainer tool. Daily builds consume the checked-in PNG data.
const fs=require('node:fs'),{Resvg}=require('@resvg/resvg-js')
const brand=name=>fs.readFileSync(require.resolve('simple-icons/icons/'+name+'.svg'),'utf8').match(/<path d="([^"]+)"/)[1]
const globe=n=>`<g mask="url(#cut)" fill="none" stroke="white" stroke-width="5"><circle cx="46" cy="46" r="31"/><ellipse cx="46" cy="46" rx="13" ry="31"/><path d="M15 46H77M21 28Q46 36 71 28M21 64Q46 56 71 64"/></g><circle cx="73" cy="73" r="18" fill="white"/><path fill="none" stroke="url(#ink)" stroke-width="5" stroke-linejoin="round" stroke-linecap="round" d="${n===1?'M68 68L74 64V82':'M67 69C68 61 80 62 79 69Q79 72 67 81H80'}"/>`
const specs={
 Reject:['ff634e','ed2343','<path d="M50 13Q67 22 80 23V46Q80 72 50 87Q20 72 20 46V23Q33 22 50 13Z"/><rect x="32" y="44" width="36" height="8" rx="4" fill="url(#ink)"/>'],
 AI:['a77aff','5841e2','<path d="M44 14Q49 45 77 52Q49 58 44 89Q38 59 10 52Q38 45 44 14M77 9Q79 23 92 26Q79 29 77 43Q74 29 61 26Q74 23 77 9"/>'],
 Meta:['2a95ff','0054eb',`<path transform="translate(10 10) scale(3.3333)" d="${brand('meta')}"/>`],
 ChinaDomain:['2ad087','00975e',globe(1)],
 'ChinaDomain-2':['2ad087','00975e',globe(2)],
 ChinaIP:['17c6b0','008584','<g stroke="white" stroke-width="6" fill="none" stroke-linejoin="round"><path d="M50 34V50M25 68V50H75V68"/><rect x="37" y="15" width="26" height="20" rx="5"/><rect x="13" y="66" width="24" height="18" rx="5"/><rect x="63" y="66" width="24" height="18" rx="5"/></g>'],
 Streaming:['ff6386','dd1260','<rect x="14" y="24" width="72" height="52" rx="14"/><path d="M43 36L65 50L43 64Z" stroke="url(#ink)" stroke-width="4" stroke-linejoin="round" fill="url(#ink)"/>'],
 Telegram:['3cbff5','0085ce',`<path transform="translate(12 12) scale(3.1667)" fill-rule="evenodd" d="${brand('telegram')}"/>`],
 Gaming:['6778ff','343fc9','<path d="M18 40Q21 24 37 26L50 28L63 26Q79 24 82 40L89 63Q91 81 76 76L63 64H37L24 76Q9 81 11 63Z"/><g stroke="url(#ink)" stroke-linecap="round" stroke-width="6"><path d="M25 46H41M33 38V54M64 50H64.5M73 41H73.5"/></g>'],
 Protect:['56afff','1765ce','<path d="M19 45L78 18Q85 15 82 22L55 81Q51 88 48 79L40 60L20 53Q12 50 19 45Z"/>']
}
const lib={}
for(const [key,[top,bottom,shape]] of Object.entries(specs)){
 lib[key]={}
 for(const theme of ['light','dark']){
 const svg=`<svg xmlns="http://www.w3.org/2000/svg" width="120" height="120" viewBox="0 0 100 100"><defs><linearGradient id="ink" x2="0" y2="1"><stop stop-color="#${top}"/><stop offset="1" stop-color="#${bottom}"/></linearGradient><mask id="cut"><rect width="100" height="100" fill="white"/><circle cx="73" cy="73" r="22"/></mask></defs><rect width="100" height="100" rx="23" fill="url(#ink)"/>${theme==='dark'?'<rect width="100" height="100" rx="23" fill="#101329" opacity=".14"/>':''}<g fill="white">${shape}</g></svg>`
 const png=new Resvg(svg).render().asPng()
 lib[key][theme]=png.toString('base64')
 }
}
fs.writeFileSync(__dirname+'/icons.json',JSON.stringify(lib,null,2)+'\n')
