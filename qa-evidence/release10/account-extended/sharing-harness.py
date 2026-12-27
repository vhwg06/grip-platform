from common import *
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.environ['CHROMIUM'],args=['--no-sandbox']);a=App(b,'CUSTOMER');o=App(b,'OTHER');g=App(b)
 def main():
  a.goto('/account/saved');a.click('Tạo danh sách');a.fill('Tên danh sách','QA named source');a.click('Lưu');wait(a,'QA named source');a.click('Đổi tên');a.fill('Tên danh sách','QA renamed source');a.click('Lưu');wait(a,'QA renamed source');ck('G41 named rename owner persisted','QA renamed source' in a.body())
  a.click('Chia sẻ');a.dump('G41-private-panel');ck('ENG-SHR-001 private by default','Danh sách riêng tư' in a.body() and a.btn('Bật chia sẻ chỉ đọc').count()==1)
  a.click('Đóng');a.goto('/products/moc');a.p.get_by_label('Gỗ tối',exact=True).check();a.click('Lưu sản phẩm');a.dump('G41-save-option')
  # If page exposes named-list chooser, use actual visible control
  if a.p.get_by_text('QA renamed source',exact=True).filter(visible=True).count():
   a.p.get_by_text('QA renamed source',exact=True).filter(visible=True).first.click();a.p.wait_for_timeout(600)
   if a.btn('Lưu').count():a.click('Lưu')
  a.goto('/account/saved');a.p.get_by_text('QA renamed source',exact=False).filter(visible=True).first.click();a.p.wait_for_timeout(600);a.dump('G41-named-list-content')
  hasitem='Ghế băng Mộc' in a.body()
  if not hasitem:
   print('G41 named list item not established via observed save action; preserve empty-list lifecycle and separate default list independent item.',flush=True)
   # use observed default list for recipient save, then named share revoke separately
   links=a.p.get_by_role('link').all()
   print('G41_VISIBLE_LIST_LINKS',[(x.inner_text(),x.get_attribute('href')) for x in links],flush=True)
  a.click('Chia sẻ');a.click('Bật chia sẻ chỉ đọc');a.click('Chia sẻ');href=a.p.get_by_role('link',name='Mở liên kết chỉ đọc').get_attribute('href')
  o.p.goto(W+'/'+href);wait(o,'QA renamed source');o.dump('G41-recipient-readonly');ck('ENG-SHR-002/003 shared named list read-only recipient','QA renamed source' in o.body() and o.btn('Đổi tên').count()==0 and o.btn('Xóa danh sách').count()==0)
  if hasitem:
   links=[e for e in o.p.get_by_role('link').all() if '#/products/' in (e.get_attribute('href') or '')];links[0].click();o.p.get_by_label('Gỗ tối',exact=True).check();o.click('Lưu sản phẩm');o.goto('/account/saved');wait(o,'Ghế băng Mộc');ck('G41 recipient independently saved same SKU','Gỗ tối' in o.body())
  else:
   o.goto('/products/moc');o.p.get_by_label('Gỗ tối',exact=True).check();o.click('Lưu sản phẩm');o.goto('/account/saved');wait(o,'Ghế băng Mộc');ck('G41 recipient independent exact selection pre-revoke','Gỗ tối' in o.body())
  a.click('Thu hồi liên kết');a.confirm();a.reload();a.dump('G41-owner-after-revoke');ck('G41 owner named list survives revoke','QA renamed source' in a.body())
  g.p.goto(W+'/'+href);g.p.wait_for_timeout(1500);g.dump('G41-revoked-fresh');ck('ENG-SHR-006 revoked link no named list in fresh visitor','QA renamed source' not in g.body() and ('thu hồi' in g.body().lower() or 'không tìm thấy' in g.body().lower()))
  o.p.goto(W+'/'+href);o.p.wait_for_timeout(1200);o.dump('G41-recipient-revoked');ck('G41 prior recipient can no longer see revoked named list','QA renamed source' not in o.body())
  o.goto('/account/saved');o.reload();wait(o,'Ghế băng Mộc');o.dump('G41-recipient-own-after');ck('G41 recipient independent saved SKU remains after revoke','Gỗ tối' in o.body())
 run('G41 actual named private/share/revoke lifecycle',main)
 (D/'sharing-results.json').write_text(json.dumps(results,ensure_ascii=False,indent=2))
