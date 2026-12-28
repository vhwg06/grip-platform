"""Functional smoke for the production frontend (mock mode); see frontend/README.md."""
import argparse, json, os, tempfile
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

def run(base, out):
    out=Path(out); out.mkdir(parents=True,exist_ok=True)
    with sync_playwright() as p:
        br=p.chromium.launch(executable_path=os.environ.get("GRIP_CHROMIUM") or None,args=["--no-sandbox"])
        for size in [390,1408]:
            ctx=br.new_context(viewport={"width":size,"height":900})
            page=ctx.new_page();errors=[];page.on('pageerror',lambda ex:errors.append(str(ex)))
            page.goto(base+'/#/content');expect(page.get_by_role('heading',name='Ý tưởng và cẩm nang')).to_be_visible()
            page.evaluate("document.fonts.ready")
            hdr=page.locator('.grip-header')
            hdr.screenshot(path=str(out/('header-mobile.png' if size==390 else 'header-desktop.png')))
            assert hdr.bounding_box()['height']==(64 if size==390 else 72)
            if size==390:
                page.get_by_role('button',name='Mở menu').click()
                expect(page.get_by_role('navigation',name='Điều hướng di động')).to_be_visible()
                page.keyboard.press('Escape')
                expect(page.get_by_role('navigation',name='Điều hướng di động')).to_have_count(0)
            page.get_by_role('button',name='Phòng ngủ',exact=True).click()
            expect(page.locator('.cards article')).to_have_count(1)
            page.get_by_role('link',name='Chọn giải pháp lưu trữ cho căn phòng',exact=True).click()
            expect(page.get_by_role('heading',name='Chọn giải pháp lưu trữ cho căn phòng',exact=True)).to_be_visible()
            assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth')
            assert not errors,errors
            ctx.close()
        page=br.new_page(viewport={"width":1440,"height":900})
        errors=[];page.on('pageerror',lambda ex:errors.append(str(ex)))
        page.goto(base+'/#/admin/content')
        page.get_by_role('link',name='Tạo nội dung').click()
        page.get_by_role('link',name='Chọn Bài viết ý tưởng',exact=True).click()
        page.get_by_label('Tiêu đề',exact=True).fill('Nội dung thử nghiệm')
        page.get_by_label('Slug (đường dẫn công khai)').fill('smoke-editorial')
        page.get_by_label('Giới thiệu',exact=True).fill('Bản thử nghiệm lúc phát triển.')
        page.locator('.block textarea').fill('Đây là nội dung thử nghiệm có kiểm soát.')
        page.get_by_role('button',name='Lưu bản nháp',exact=True).click()
        expect(page.get_by_role('status').filter(has_text='Đã lưu bản nháp.')).to_be_visible()
        editor=page.url
        assert not editor.endswith('/new'),editor
        page.get_by_role('link',name='Xem trước bản đã lưu').click()
        expect(page.get_by_text('Bản xem trước riêng tư',exact=False)).to_be_visible()
        page.goto(base+'/#/content/smoke-editorial')
        expect(page.get_by_role('heading',name='Nội dung không khả dụng')).to_be_visible()
        page.goto(editor)
        page.get_by_role('button',name='Xuất bản ngay').click()
        page.get_by_role('button',name='Xác nhận',exact=True).click()
        expect(page.get_by_role('status').filter(has_text='Đã cập nhật trạng thái')).to_be_visible()
        page.get_by_label('Tiêu đề',exact=True).fill('Bản nháp chưa hiển thị')
        page.get_by_role('button',name='Lưu bản nháp',exact=True).click()
        expect(page.get_by_role('status').filter(has_text='Đã lưu bản nháp.')).to_be_visible()
        page.goto(base+'/#/content/smoke-editorial')
        expect(page.get_by_role('heading',name='Nội dung thử nghiệm',exact=True)).to_be_visible()
        page.goto(editor);page.get_by_role('button',name='Ngừng xuất bản',exact=True).click()
        page.get_by_role('button',name='Xác nhận',exact=True).click()
        expect(page.get_by_role('status').filter(has_text='Đã cập nhật trạng thái')).to_be_visible()
        page.goto(base+'/#/content/smoke-editorial')
        expect(page.get_by_role('heading',name='Nội dung không khả dụng')).to_be_visible()
        assert not errors,errors
        br.close()
    print(json.dumps({'passed':['390px/1408px header geometry','mobile keyboard menu','topic filtering and guide detail','draft not public','private preview','publish, edit isolation, unpublish'],'screenshots':str(out)},ensure_ascii=False))

if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--base',default='http://127.0.0.1:4173');a.add_argument('--out',default=tempfile.gettempdir()+'/grip-visuals')
    x=a.parse_args();run(x.base,x.out)
