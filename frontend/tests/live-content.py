"""Run inside a fresh local DB/Redis/API acceptance harness. Starts Vite in live mode, tests against the real Rust API."""
import os,socket,subprocess,time,uuid,urllib.parse,urllib.request,struct,zlib
from playwright.sync_api import sync_playwright,expect
api=os.environ['GRIP_TEST_API']; u=urllib.parse.urlparse(api)
assert u.hostname in ('127.0.0.1','localhost'); slug='live-cms-'+uuid.uuid4().hex[:9]
server=None
base=os.environ.get('GRIP_TEST_WEB','').rstrip('/')
if base:
 assert urllib.parse.urlparse(base).hostname in ('127.0.0.1','localhost')
else:
 with socket.socket() as s:s.bind(('127.0.0.1',0)); port=s.getsockname()[1]
 base='http://127.0.0.1:'+str(port)
 env={**os.environ,'VITE_API_MODE':'live','VITE_API_BASE_URL':'/api/v1','GRIP_API_PROXY_TARGET':u.scheme+'://'+u.netloc}
 server=subprocess.Popen(['node','node_modules/vite/bin/vite.js','--host','127.0.0.1','--port',str(port),'--strictPort'],env=env,stdout=subprocess.DEVNULL,stderr=subprocess.STDOUT)
try:
 for _ in range(80):
  try:
   if urllib.request.urlopen(base,timeout=.25).status==200:break
  except Exception:time.sleep(.15)
 else:raise AssertionError('Vite did not start')
 with sync_playwright() as p:
  b=p.chromium.launch(executable_path=os.getenv('GRIP_CHROMIUM') or None,args=['--no-sandbox'])
  staff=b.new_context(viewport={'width':1440,'height':880});visitor=b.new_context(viewport={'width':390,'height':844})
  page=staff.new_page(); other=visitor.new_page(); errors=[];page.on('pageerror',lambda e:errors.append(str(e)));other.on('pageerror',lambda e:errors.append(str(e)))
  page.goto(base+'/#/admin/content');expect(page.get_by_role('link',name='Đăng nhập quản trị')).to_be_visible()
  assert staff.request.post(base+'/api/v1/admin/session',data={'token':os.environ['ADMIN_TOKEN']}).status in (200,204)
  page.get_by_role('button',name='Kiểm tra lại').click()
  page.get_by_text('Quản lý phân loại',exact=True).click()
  newtag='Chủ đề thử '+uuid.uuid4().hex[:6]
  page.get_by_label('Tên phân loại mới').fill(newtag)
  page.get_by_role('button',name='Thêm phân loại').click()
  expect(page.get_by_role('status').filter(has_text='Đã tạo phân loại')).to_be_visible()
  page.get_by_role('link',name='Tạo nội dung',exact=True).click()
  page.get_by_role('link',name='Chọn Bài viết ý tưởng',exact=True).click()
  page.get_by_role('checkbox',name=newtag,exact=True).check()
  page.get_by_label('Tiêu đề',exact=True).fill('Bài viết thử thực tế');page.get_by_label('Slug (đường dẫn công khai)').fill(slug)
  page.get_by_label('Giới thiệu',exact=True).fill('Mẫu kiểm thử tích hợp cục bộ.');page.locator('.block textarea').fill('Bản ghi kiểm thử tổng hợp.')
  # Synthetic 1x1 RGB PNG made just for this test.
  def chunk(t,x):return struct.pack('>I',len(x))+t+x+struct.pack('>I',zlib.crc32(t+x)&0xffffffff)
  png=b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',1,1,8,2,0,0,0))+chunk(b'IDAT',zlib.compress(b'\0\x66\x88\xaa'))+chunk(b'IEND',b'')
  page.get_by_label('Loại khối').select_option('media');page.get_by_role('button',name='Thêm khối').click()
  page.locator('input[type=file]').set_input_files({'name':'synthetic.png','mimeType':'image/png','buffer':png})
  expect(page.get_by_role('status').filter(has_text='Đã tải ảnh')).to_be_visible()
  page.get_by_label('Mô tả thay thế').fill('Hình tổng hợp kiểm thử')
  page.get_by_role('button',name='Lưu bản nháp',exact=True).click()
  expect(page.get_by_role('status').filter(has_text='Đã lưu bản nháp')).to_be_visible()
  page.get_by_role('link',name='Xem trước bản đã lưu').click()
  page.wait_for_function("Array.from(document.images).some(i=>i.alt==='Hình tổng hợp kiểm thử'&&i.complete&&i.naturalWidth===1)")
  page.get_by_role('link',name='Quay lại bản nháp').click()
  other.goto(base+'/#/content/'+slug);expect(other.get_by_role('heading',name='Nội dung không khả dụng')).to_be_visible()
  page.get_by_role('button',name='Xuất bản ngay').click();page.get_by_role('button',name='Xác nhận',exact=True).click()
  expect(page.get_by_role('status').filter(has_text='Đã cập nhật trạng thái')).to_be_visible()
  other.reload();expect(other.get_by_role('heading',name='Bài viết thử thực tế',exact=True)).to_be_visible()
  expect(other.locator('.content-reading .tags').get_by_role('link',name=newtag,exact=True)).to_be_visible()
  image=other.get_by_role('img',name='Hình tổng hợp kiểm thử')
  expect(image).to_be_visible()
  other.wait_for_function("Array.from(document.images).some(i=>i.alt==='Hình tổng hợp kiểm thử'&&i.complete&&i.naturalWidth===1)")
  media_url=image.get_attribute('src')
  editor=page.url
  page.get_by_role('link',name='Kho nội dung').click()
  page.get_by_role('link',name='Nội dung nổi bật',exact=True).click()
  expect(page.get_by_role('heading',name='Nội dung nổi bật',exact=True)).to_be_visible()
  page.get_by_label('Vị trí',exact=True).select_option('available')
  rank=page.locator('.desktop-table').get_by_role('spinbutton',name='Thứ tự Bài viết thử thực tế',exact=True);rank.fill('1')
  page.get_by_role('button',name='Lưu vị trí',exact=True).click()
  expect(page.get_by_role('status').filter(has_text='Đã cập nhật vị trí nổi bật.')).to_be_visible()
  page.get_by_label('Vị trí',exact=True).select_option('featured')
  expect(page.get_by_role('link',name='Bài viết thử thực tế',exact=True)).to_be_visible()
  other.goto(base+'/#/content');expect(other.locator('.lead').get_by_role('heading',name='Bài viết thử thực tế')).to_be_visible()
  page.goto(editor)


  page.get_by_role('button',name='Lưu trữ nội dung').click();page.get_by_role('button',name='Xác nhận',exact=True).click()
  expect(page.get_by_role('status').filter(has_text='Đã cập nhật trạng thái')).to_be_visible()
  other.goto(base+'/#/content/'+slug);expect(other.get_by_role('heading',name='Nội dung không khả dụng')).to_be_visible()
  assert visitor.request.get(base+media_url).status==404
  assert not errors,errors;b.close()
 print('PASS: live Svelte + Rust + PG + Redis; guest denied staff, private draft and uploaded media, publish and archive from browser, separate anonymous mobile visitor sees only live content')
finally:
 if server:server.terminate();server.wait(timeout=12)
