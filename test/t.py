import pathlib
from playwright.sync_api import sync_playwright
mock="""
const store=window.store=new Map();let cb;
const snap=()=>({docs:[...store].map(([id,v])=>({id,data:()=>structuredClone(v)}))});
const col={doc:id=>({set:async v=>{store.set(id,structuredClone(v));cb(snap())},delete:async()=>{store.delete(id);cb(snap())}}),onSnapshot:f=>{cb=f;setTimeout(()=>f(snap()))}};
window.claude={use:async n=>({downloads:{save:async r=>{window.saved=r}},db:{collection:()=>col},user:{id:async()=>'u1'},sample:{json:async()=>({ringkasan:'Tim sepakat <b>rilis</b> Senin.',keputusan:['Rilis Senin'],tugas:[{apa:'Kirim laporan',siapa:'Budi',tenggat:'2020-01-01'}]})}})[n]};
"""
with sync_playwright() as p:
    b=p.chromium.launch()
    for w in (375,1280):
        pg=b.new_page(viewport={'width':w,'height':900});errs=[]
        pg.on('pageerror',lambda e:errs.append(str(e)))
        pg.add_init_script(mock); pg.goto((pathlib.Path(__file__).parent.parent/'index.html').as_uri())
        pg.get_by_role('button',name='Tambah rapat').click()
        pg.fill('#judul','Rapat mingguan, operasional'); pg.fill('#lokasi','Ruang Melati'); pg.fill('#link','meet.google.com/abc-defg-hij')
        pg.fill('#agenda','Target minggu ini'); pg.get_by_role('button',name='Simpan rapat').click()
        pg.get_by_role('button',name='Notulen',exact=True).click()
        pg.fill('#catatan','Budi kirim laporan'); pg.get_by_role('button',name='Buat recap').click()
        pg.get_by_text('Terlambat ·').wait_for()
        pg.get_by_role('button',name='Buat ulang recap').click(); pg.wait_for_timeout(200)
        assert pg.get_by_role('checkbox').count()==1
        assert pg.get_by_text('<b>rilis</b>').count()==1
        pg.get_by_role('button',name='Rapat',exact=True).click()
        assert 'calendar.google.com' in pg.get_by_role('link',name='Pasang pengingat di Google Calendar').get_attribute('href')
        pg.get_by_role('button',name='Unduh pengingat (.ics)').click()
        f=pg.evaluate('saved.data'); assert f.count('BEGIN:VALARM')==2 and r'mingguan\, operasional' in f and 'DTSTART:2' in f,f
        pg.get_by_role('button',name='Notulen',exact=True).click()
        assert pg.get_by_role('link',name='Ingatkan').count()==1
        pg.get_by_role('button',name='Isi format notulen').click(); pg.get_by_role('button',name='Catat jam').click()
        pg.keyboard.type('mulai'); pg.wait_for_timeout(100)
        assert 'mulai' in pg.evaluate('[...items.values()].find(x=>x.type=="meeting").catatan')
        assert 'mulai' in pg.evaluate('(async()=>0, [...store.values()].find(x=>x.type=="meeting").catatan)')
        pg.get_by_role('button',name='Unduh notulen').click()
        n=pg.evaluate('saved.data'); assert 'NOTULEN:' in n and 'Pembahasan:' in n and '- [ ] Kirim laporan' in n,n
        assert pg.evaluate('document.documentElement.scrollWidth')<=w
        pg.get_by_role('button',name='Tindak lanjut',exact=True).click(); pg.get_by_role('checkbox').check()
        assert pg.get_by_text('Terlambat ·').count()==0
        pg.get_by_role('button',name='Rapat',exact=True).click()
        pg.get_by_role('button',name='Tindak lanjut',exact=True).click()
        pg.get_by_role('button',name='Buka notulen: Rapat mingguan, operasional').click()
        assert pg.locator('#catatan').is_visible()
        pg.get_by_role('button',name='Lihat rapat').click(); pg.get_by_role('button',name='Buka notulen',exact=True).click()
        assert pg.locator('#catatan').is_visible()
        assert pg.evaluate('document.documentElement.scrollWidth')<=w
        assert not errs,errs
        print(w,'ok')
    base=mock;url=(pathlib.Path(__file__).parent.parent/'index.html').as_uri()
    def page(m):
        pg=b.new_page();pg.add_init_script(m);pg.goto(url);return pg
    def new(pg,n):
        pg.get_by_role('button',name='Tambah rapat').click();pg.fill('#judul',n);pg.get_by_role('button',name='Simpan rapat').click()
    one="[...items.values()].find(x=>x.type=='meeting')"
    # 1: ubah rapat setelah mengetik notulen
    pg=page(base);new(pg,'A');pg.get_by_role('button',name='Notulen',exact=True).click();pg.fill('#catatan','notulen penting');pg.get_by_role('button',name='Lihat rapat').click();pg.get_by_role('button',name='Ubah rapat').click();pg.get_by_role('button',name='Simpan rapat').click()
    assert pg.evaluate(one+'.catatan')=='notulen penting', '1 notulen bertahan setelah Ubah rapat'
    # 2: menambah sebelum data termuat
    pg=page(base.replace("window.claude={use:async n=>(","window.claude={use:async n=>(n==='db'&&await new Promise(r=>setTimeout(r,1500)),"));
    btn=pg.get_by_role('button',name='Tambah rapat')
    assert not btn.is_enabled(), 'tombol harus terkunci sampai data termuat'
    
    # 3: simpan gagal lalu ada pembaruan dari server
    pg=page(base);new(pg,'A');pg.get_by_role('button',name='Notulen',exact=True).click();pg.wait_for_timeout(100)
    pg.evaluate("window.real=col.doc;col.doc=id=>({set:async()=>{throw 1},delete:async()=>{throw 1}})");pg.fill('#catatan','belum terkirim');pg.wait_for_timeout(100)
    pg.evaluate("col.doc=window.real;col.doc('lain').set({type:'task',apa:'x',selesai:false,tenggat:'',siapa:''})");pg.wait_for_timeout(100)
    assert pg.evaluate(one+'.catatan')=='belum terkirim', '3 catatan gagal-simpan tetap ada di layar'
    print('regresi ok')
    # tanpa claude.ai: data bertahan setelah muat ulang
    pg=b.new_page();pg.goto(url)
    pg.get_by_role('button',name='Tambah rapat').click();pg.fill('#judul','Lokal');pg.get_by_role('button',name='Simpan rapat').click()
    pg.get_by_role('button',name='Buka notulen',exact=True).click();pg.fill('#catatan','tetap ada')
    pg.reload();pg.get_by_role('button',name='Notulen',exact=True).click();pg.get_by_role('button',name='Lokal').click()
    assert pg.input_value('#catatan')=='tetap ada'
    with pg.expect_download() as d: pg.get_by_role('button',name='Unduh notulen').click()
    assert d.value.suggested_filename.startswith('notulen-')
    print('lokal ok')
    # terjemahan otomatis: lewat Claude, lewat Chrome, dan tanpa dukungan
    def notulen(init):
        pg=b.new_page();pg.add_init_script(init);pg.goto(url)
        pg.get_by_role('button',name='Tambah rapat').click();pg.fill('#judul','T');pg.get_by_role('button',name='Simpan rapat').click()
        pg.get_by_role('button',name='Buka notulen',exact=True).click();pg.get_by_role('button',name='Nyalakan terjemahan otomatis').click()
        pg.locator('#catatan').press_sequentially('halo\n- ');return pg
    claude=mock.replace("sample:{json:async()=>(","sample:{json:async q=>q.startsWith('Terjemahkan')?JSON.parse(q.split('\\n')[1]).map(x=>'EN '+x):(")
    for init in (claude,"localStorage.clear();window.Translator={create:async()=>({translate:async x=>'EN '+x})}"):
        pg=notulen(init);pg.get_by_text('EN halo').wait_for()
        assert pg.inner_text('#hasil').startswith('EN halo\n-')
    # tetap muncul selama masih mengetik tanpa jeda
    pg=notulen("localStorage.clear();window.Translator={create:async()=>({translate:async x=>'EN '+x})}")
    pg.locator('#catatan').press_sequentially('terus mengetik tanpa berhenti sama sekali',delay=80)
    assert 'EN - terus' in pg.inner_text('#hasil'),pg.inner_text('#hasil')
    pg=notulen("localStorage.clear();delete window.Translator;delete self.constructor.prototype.Translator");pg.get_by_text('belum bisa menerjemahkan').wait_for()
    print('terjemahan ok')
    b.close()
