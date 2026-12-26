def draftarticle(slug,title):
 go('/admin/content/new');lab('Tiêu đề').fill(title);lab('Slug (đường dẫn công khai)').fill(slug);lab('Giới thiệu').fill('Tóm tắt tổng hợp QA');lab('Phòng bếp').check();lab('Nội dung').fill('Đo và chọn đồ nội thất phù hợp.')
def pubarticle():btn('Lưu bản nháp');btn('Xuất bản ngay');btn('Xác nhận')
def feature(title,position):
 lab('Thứ tự '+title).fill(str(position));p.get_by_role('row').filter(has_text=title).get_by_role('button',name='Lưu vị trí').click();pause()
def wait_heading(name):p.get_by_role('heading',name=name,exact=True).wait_for(timeout=10000)
try:
 p=staff;draftarticle('qa-r7-b','QA B related');pubarticle();bid=p.url
 draftarticle('qa-r7-a','QA A product and related');sel('Loại khối','Sản phẩm');btn('Thêm khối');sel('Sản phẩm','GRIP Handle QA');sel('Loại khối','Nội dung liên quan');btn('Thêm khối');sel('Nội dung liên quan','QA B related');pubarticle();aid=p.url
 p=guest;go('/content/qa-r7-a');wait_heading('QA A product and related');p.get_by_role('link',name='GRIP Handle QA',exact=True).wait_for(timeout=8000);snap('g17-initial');result('G17-initial','180.000' in body() and p.get_by_role('link',name=re.compile('QA B related')).count()==1,body())
 p.get_by_role('link',name='GRIP Handle QA',exact=True).click();p.get_by_role('radio',name='Red').wait_for();result('G17-canonical-navigation','#/products/grip-handle-a' in p.url and 'qa-red200' in body(),body()[:800])
 p=staff;p.goto(editurl);fresh();edit_variant(2,225000,0,True,True)
 p=guest;go('/content/qa-r7-a');fresh();wait_heading('QA A product and related');result('G17-price-current','225.000' in body() and '180.000' not in body(),body());snap('g17-price-current')
 # Stock of another active variant may remain, so public article price should update, variant default stock separately tested at PDP.
 p=staff;p.goto(editurl);fresh();btn('Ngừng kinh doanh');btn('Xác nhận')
 p=guest;fresh();wait_heading('QA A product and related');result('G17-discontinued',gget('/catalog/products/grip-handle-a').status==404 and not p.get_by_role('link',name='GRIP Handle QA',exact=True).count() and '225.000' not in body(),body());snap('g17-discontinued')
 p=staff;go('/admin/content/featured');sel('Vị trí','Tất cả đã xuất bản');pause();feature('QA B related',1);feature('QA A product and related',2)
 p=guest;go('/content');fresh();p.get_by_role('link',name=re.compile('QA B related')).first.wait_for(timeout=10000);result('G19-featured-order','QA B related' in body().split('Khám phá theo phòng')[0] and body().find('QA B related')<body().find('QA A product and related'),body());snap('g19-featured')
 p=staff;go('/admin/content/featured');p.get_by_role('row').filter(has_text='QA B related').get_by_role('button',name='Bỏ nổi bật').click();pause()
 p=guest;fresh();p.get_by_role('link',name=re.compile('QA B related')).first.wait_for(timeout=10000);result('G19-unfeature','QA A product and related' in body().split('Khám phá theo phòng')[0] and 'QA B related' not in body().split('Khám phá theo phòng')[0] and 'QA B related' in body().split('Khám phá theo phòng')[-1],body());snap('g19-unfeature')
 p=staff;p.goto(bid);pause();btn('Ngừng xuất bản');btn('Xác nhận')
 p=guest;go('/content/qa-r7-a');fresh();wait_heading('QA A product and related');result('G19-no-related',not p.get_by_role('link',name=re.compile('QA B related')).count(),body());go('/content');fresh();p.get_by_role('link',name=re.compile('QA A product and related')).first.wait_for(timeout=10000);result('G19-not-discoverable','QA B related' not in body(),body());snap('g19-unpublished')
 p=staff;p.goto(bid);pause();btn('Lưu trữ nội dung');btn('Xác nhận');go('/admin/content');sel('Trạng thái','Đã lưu trữ');pause();result('G19-archived','QA B related' in body() and 'Đã lưu trữ' in body(),body());snap('g19-archived')
except Exception as e:record('G17-G19-harness','BLOCKED',str(e)[:1300]);snap('g17-g19-blocker')

