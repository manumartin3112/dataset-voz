export function validateWav(buffer) {
 const b=new Uint8Array(buffer),v=new DataView(buffer),text=(i,n)=>String.fromCharCode(...b.slice(i,i+n));
 if(b.length<44||b.length>8000000||text(0,4)!=='RIFF'||text(8,4)!=='WAVE'||v.getUint32(4,true)+8!==b.length) throw Error('WAV inválido');
 let format=null,bytes=null,start=0;
 for(let p=12;p+8<=b.length;){const n=v.getUint32(p+4,true),end=p+8+n;if(end>b.length)throw Error('WAV incompleto');
  if(text(p,4)==='fmt '){if(n<16||format)throw Error('Formato inválido');format={type:v.getUint16(p+8,true),channels:v.getUint16(p+10,true),rate:v.getUint32(p+12,true),align:v.getUint16(p+20,true),bits:v.getUint16(p+22,true)};}
  if(text(p,4)==='data'){if(bytes!==null)throw Error('Datos duplicados');bytes=n;start=p+8;}p=end+(n%2);
 }
 if(!format||bytes===null||format.type!==1||format.channels!==1||format.bits!==16||format.align!==2||bytes%2||![16000,22050,24000,32000,44100,48000,96000].includes(format.rate))throw Error('Usa WAV PCM mono de 16 bits');
 const seconds=bytes/2/format.rate;if(seconds<3||seconds>30)throw Error('Graba entre 3 y 30 segundos');
 // Ventanas de 30 ms, sin normalizar la amplitud antes del análisis.
 const levels=[],size=Math.round(.03*format.rate);
 let clipped=0,total=0,sum=0;
 for(let i=0;i<bytes/2;i++){
  const sample=v.getInt16(start+2*i,true)/32768;
  if(Math.abs(sample)>=.999)clipped++;
  sum+=sample*sample;total+=sample*sample;
  if((i+1)%size===0){levels.push(10*Math.log10(sum/size+1e-20));sum=0;}
 }
 levels.sort((a,b)=>a-b);
 const db=q=>levels[Math.floor(q*(levels.length-1))];
 const loud=db(.95),range=loud-db(.10),rms=Math.sqrt(total/(bytes/2));
 const active=levels.filter(x=>x>Math.max(-70,loud-30)).length*size/format.rate;
 if(rms<.0002 || active<1 || (rms<.005 && range<12))throw Error('Hay demasiado silencio o poca señal. Acércate al micrófono y repite.');
 if(clipped/(bytes/2)>=.01)throw Error('La grabación está saturada. Aléjate un poco del micrófono y repite.');
 if(range<2)throw Error('Señal casi constante. Comprueba el micrófono y repite en un lugar tranquilo.');
 return {seconds,sample_rate:format.rate,active_seconds:+active.toFixed(3),dynamic_range_db:+range.toFixed(2),clipped_percent:+(200*clipped/bytes).toFixed(4)};
}
export async function sha256(bytes){return Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',bytes)),x=>x.toString(16).padStart(2,'0')).join('');}
