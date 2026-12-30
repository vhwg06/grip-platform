// Native CMS authoring with isolated synthetic content and read-only guest browse; localhost only.
const {chromium}=require('playwright'),assert=require('node:assert/strict'),{randomUUID}=require('node:crypto');
(async()=>{
 const u=new URL(process.env.GRIP_TEST_WEB);assert.equal(u.hostname,'127.0.0.1');const base=u.origin+'/',api=base+'api/v1',key=randomUUID().slice(0,8);
 const browser=await chromium.launch({headless:true,executablePath:process.env.GRIP_CHROMIUM,args:['--no-sandbox']});
 try{
  const staff=await browser.newContext({viewport:{width:1440,height:900}}),guest=await browser.newContext({viewport:{width:390,height:900}}),page=await staff.newPage(),visitor=await guest.newPage(),errors=[];
  for(const p of [page,visitor]){p.setDefaultTimeout(20000);p.on('pageerror',e=>errors.push(e.message));}
  const call=async(ctx,method,path,data,want=200)=>{const r=await ctx.request.fetch(api+path,{method,...(data===undefined?{}:{data})});assert.equal(r.status(),want,method+' '+path);return r.status()===204?null:await r.json();};
  await page.goto(base+'#/admin/products');await page.getByRole('button',{name:'Dùng mã thiết lập quản trị'}).click();await page.getByLabel('Mã truy cập quản trị').fill(process.env.ADMIN_TOKEN);await page.getByRole('button',{name:'Đăng nhập',exact:true}).click();await page.getByRole('heading',{name:'Sản phẩm',exact:true}).waitFor();
  const slug='cms-category-ui-'+key,title='Synthetic category article '+key;
  await page.goto(base+'#/admin/content');await page.getByRole('link',{name:'Tạo nội dung',exact:true}).click();await page.getByRole('link',{name:'Chọn Bài viết ý tưởng',exact:true}).click();
  await page.getByLabel('Tiêu đề',{exact:true}).fill(title);await page.getByLabel('Slug (đường dẫn công khai)').fill(slug);await page.getByLabel('Giới thiệu',{exact:true}).fill('Synthetic CMS regression summary');
  await page.locator('.block textarea').fill('Synthetic paragraph');const add=async kind=>{await page.getByLabel('Loại khối').selectOption(kind);await page.getByRole('button',{name:'Thêm khối',exact:true}).click();};
  await add('heading');await page.locator('.block').last().locator('textarea').fill('Synthetic heading');await page.getByRole('button',{name:'Di chuyển khối 2 lên',exact:true}).click();
  await add('media');await page.getByLabel('Tài nguyên ảnh').fill('/assets/storefront/21a9cbcb40e42432.webp');await page.getByLabel('Mô tả thay thế').fill('Synthetic approved local product image');
  await add('product');await page.locator('.block').last().locator('select').selectOption('moc');
  await add('category');const categorySelect=page.locator('.block').last().locator('select');await categorySelect.selectOption({label:'Ghế băng'});assert.equal(await categorySelect.inputValue(),'bench');
  const created=page.waitForResponse(r=>r.url().endsWith('/admin/content')&&r.request().method()==='POST');
  await page.getByRole('button',{name:'Lưu bản nháp',exact:true}).click();const res=await created;assert.equal(res.status(),200);const doc=await res.json();
  assert.deepEqual(doc.blocks.map(x=>x.kind),['heading','paragraph','media','product','category']);assert.equal(doc.blocks[4].value,'bench');
  await page.getByRole('link',{name:'Xem trước bản đã lưu'}).waitFor();const editor=page.url();
  await page.getByRole('link',{name:'Xem trước bản đã lưu'}).click();const cta=page.getByRole('link',{name:'Khám phá ghế băng →',exact:true});await cta.waitFor();assert.equal(await cta.getAttribute('href'),'#/catalog?category=bench');
  await page.getByText('Bản xem trước riêng tư',{exact:false}).waitFor();await visitor.goto(base+'#/content/'+slug);await visitor.getByRole('heading',{name:'Nội dung không khả dụng',exact:true}).waitFor();
  assert.equal((await guest.request.get(api+'/content/'+slug)).status(),404);
  await page.getByRole('link',{name:'Quay lại bản nháp'}).click();
  const publish=page.getByRole('button',{name:'Xuất bản ngay',exact:true});assert.ok(await publish.isEnabled());await publish.click();
  const req=page.waitForResponse(r=>r.url().endsWith('/admin/content/'+doc.id+'/publish')&&r.request().method()==='POST');
  await page.getByRole('button',{name:'Xác nhận',exact:true}).click();assert.equal((await req).status(),200);
  await page.getByText('Đã cập nhật trạng thái xuất bản.',{exact:true}).waitFor();
  await visitor.reload();await visitor.getByRole('heading',{name:title,exact:true}).waitFor();
  await visitor.getByRole('heading',{name:'Synthetic heading',exact:true}).waitFor();await visitor.getByText('Synthetic paragraph',{exact:true}).waitFor();
  await visitor.getByRole('img',{name:'Synthetic approved local product image',exact:true}).waitFor();
  const liveCTA=visitor.getByRole('link',{name:'Khám phá ghế băng →',exact:true});await liveCTA.waitFor();assert.equal(await liveCTA.getAttribute('href'),'#/catalog?category=bench');
  assert.ok(await visitor.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
  await liveCTA.click();await visitor.waitForURL('**/#/catalog?category=bench');await visitor.locator('.browse').getByRole('heading',{name:'Ghế băng',exact:true}).waitFor();await visitor.locator('.catalog-results .grid').getByText('Ghế băng Mộc',{exact:true}).waitFor();await visitor.locator('article.content-reading').waitFor({state:'detached'});
  // Inactive category remains readable in Catalog but no longer eligible for Content CTA.
  const cat=(await call(staff,'GET','/admin/references')).find(x=>x.kind==='category'&&x.name==='Ghế băng');
  const retired=await call(staff,'PUT','/admin/references/'+cat.id,{...cat,active:false});
  assert.ok(!(await call(guest,'GET','/content-categories')).some(c=>c.key==='bench'));const projection=visitor.waitForResponse(r=>r.url().endsWith('/content-categories')&&r.request().method()==='GET');await visitor.goto(base+'#/content/'+slug);const p=await projection;assert.equal(p.status(),200);const current=await p.json();assert.ok(!current.some(c=>c.key==='bench'));await visitor.locator('article.content-reading').getByRole('heading',{name:title,exact:true}).waitFor();await liveCTA.waitFor({state:'hidden'});assert.equal(await liveCTA.count(),0);
  await page.goto(editor);await page.reload();await page.getByText(/Khối 5: Danh mục tham chiếu không còn khả dụng/).waitFor();assert.equal(await publish.isEnabled(),false);
  await page.getByRole('link',{name:'Xem trước bản đã lưu'}).click();await page.getByText('Danh mục không khả dụng.',{exact:true}).waitFor();assert.equal(await cta.count(),0);
  await call(staff,'PUT','/admin/references/'+cat.id,{...retired,active:true});
  await visitor.reload();await liveCTA.waitFor();assert.equal(await liveCTA.getAttribute('href'),'#/catalog?category=bench');
  assert.deepEqual(errors,[]);console.log('PASS G46 native article block authoring/reorder/media/product/category, private preview, HTTP200 publish, anonymous read & canonical browse CTA, inactive warning/omission and recovery');
 }finally{await browser.close();}
})().catch(e=>{console.error(e.stack);process.exitCode=1;});

