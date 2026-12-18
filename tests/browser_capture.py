"""Recorrido local de Pages con Chromium, audio sintético y receptor simulado."""
from hashlib import sha256
import json
import math
import os
from email.parser import BytesParser
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
import shutil
import struct
import tempfile
import threading
import wave
from playwright.sync_api import sync_playwright, expect


def main():
    with tempfile.TemporaryDirectory() as work:
        root=Path(work)
        for f in ("app.js","index.html","quality.mjs","recorder.js"):
            shutil.copyfile(f,root/f)
        (root/"config.js").write_text("window.COLLECTION_CONFIG={endpoint:'/simulate'};")
        with wave.open(str(root/"mic.wav"),"wb") as out:
            out.setparams((1,2,16000,0,"NONE","not compressed"))
            out.writeframes(b"".join(struct.pack("<h",int(9000*math.sin(i*.17)*
                (0.53+0.46*math.sin(i*.0019)))) for i in range(16000*32)))
        received=[]
        digests=set()
        class Handler(SimpleHTTPRequestHandler):
            def __init__(self,*args,**kwargs):
                super().__init__(*args,directory=str(root),**kwargs)
            def do_POST(self):
                assert self.path=="/simulate"
                data=self.rfile.read(int(self.headers["Content-Length"]))
                msg=BytesParser().parsebytes(b"Content-Type: "+self.headers["Content-Type"].encode()+b"\r\n\r\n"+data)
                meta, audio=msg.get_payload()
                item=json.loads(meta.get_payload(decode=True))
                assert audio.get_payload(decode=True).startswith(b"RIFF")
                digests.add(sha256(audio.get_payload(decode=True)).digest())
                received.append(item)
                self.send_response(201)
                self.send_header("Content-Type","application/json")
                self.end_headers()
                self.wfile.write(json.dumps(dict(saved=True,id=item["id"],count=len(received),
                    complete=len(received)==4)).encode())
        with ThreadingHTTPServer(("127.0.0.1",0),Handler) as server, sync_playwright() as pw:
            threading.Thread(target=server.serve_forever,daemon=True).start()
            browser=pw.chromium.launch(channel=os.getenv("VOICEQR_BROWSER"),args=[
                "--use-fake-device-for-media-stream","--use-fake-ui-for-media-stream",
                "--use-file-for-fake-audio-capture="+str(root/"mic.wav")])
            try:
                page=browser.new_page(viewport={"width":360,"height":780})
                page.goto(f"http://127.0.0.1:{server.server_port}")
                for name,val in [("nombre","Ficticia"),("apellido","Prueba"),("edad","17")]:
                    page.fill("#f_"+name,val)
                page.select_option("#f_sexo",index=1)
                page.select_option("#f_nac","Otra")
                assert page.locator("#studyLink,#scriptType,#forgetLink").count()==0
                for phrase in ("#ph1","#ph2"):
                    expect(page.locator(phrase)).to_have_text("Ficticia Prueba")
                assert page.locator("body").evaluate("(e)=>e.scrollWidth<=innerWidth")
                for i in range(4):
                    key=f"{i//2}_{i%2}"
                    button=page.locator("#recbtn_"+key)
                    button.click()
                    expect(button).to_contain_text("Detener")
                    # Chromium puede reiniciar el WAV en cada apertura del micrófono.
                    # Esperar audio real y variar la duración para que cada toma sea distinta.
                    page.wait_for_function(
                        "seconds => active && active.chunks.reduce((n, c) => n + c.length, 0)"
                        " >= seconds * active.ctx.sampleRate",
                        arg=3.6 + i * 0.7, timeout=16000)
                    button.click()
                    page.wait_for_function("() => !busy && !active")
                    expect(page.locator("#st_"+key), page.locator("#msg").inner_text()).to_have_text("Grabado")
                page.check("#consent")
                page.click("#btn_submit")
                expect(page.locator("#msg")).to_contain_text("enviadas correctamente")
                assert len(digests)==4
                assert len(received)==4 and all(r["age"]==17 and r["script"]=="original" for r in received)
                assert len({r["id"] for r in received})==4
                assert len({r["session"] for r in received})==1
                assert len({r["study_id"] for r in received})==1
                assert len({r["session_date"] for r in received})==1
                assert all(r["first_name"]=="Ficticia" and r["last_name"]=="Prueba" for r in received)
                assert page.evaluate("localStorage.length")==0
                print("OK · 360 px, nombre en ambas frases, cuatro WAV y confirmación sin vínculo persistente")
            finally:
                browser.close()
                server.shutdown()


if __name__=="__main__":
    main()
