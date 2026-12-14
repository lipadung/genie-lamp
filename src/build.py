# template.html + 에셋 → prototype/index.html (실행: python3 src/build.py, Pillow 필요)
import base64, io, re
from pathlib import Path
from PIL import Image
here=Path(__file__).resolve().parent
src=here.parent/'아이콘 에셋'
def uri(im,fmt,mime,**kw):
    b=io.BytesIO(); im.save(b,fmt,**kw); return f'data:{mime};base64,'+base64.b64encode(b.getvalue()).decode()
A=[]
for i in range(1,11):
    w,h=map(float,re.search(r'viewBox="0 0 ([\d.]+) ([\d.]+)"',open(f'{src}/Asset {i}.svg').read()).groups())
    im=Image.open(here/f'hi/{i}.png'); im=im.resize((im.width//2,im.height//2),Image.LANCZOS)
    A.append(f'["{uri(im,"PNG","image/png",optimize=True)}",{int(w)},{int(h)}]')
raw=lambda f,m: f'data:{m};base64,'+base64.b64encode(open(here/f,'rb').read()).decode()
html=open(here/'template.html').read().replace('__BIGGLOW__',raw('chat_assets/d110111e911e4b65.png','image/png')).replace('__BIGSTAR__',raw('chat_assets/6b994410d4a0113e.svg','image/svg+xml')).replace('__STARGLOW__',raw('chat_assets/9fcce9de75ffe86b.png','image/png')).replace('__STAR__',raw('chat_assets/7bf02b2d09bc27f6.svg','image/svg+xml')).replace('__GLITTER__',raw('chat_assets/glitter.webp','image/webp')).replace('__MOON__',raw('chat_assets/1f65fefdb1e97725.svg','image/svg+xml')).replace('__ASSETS__','['+',\n'.join(A)+']')
open(here.parent/'prototype/index.html','w').write(html)
print(len(html)//1024,'KB')
