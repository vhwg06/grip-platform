/** Local demonstration workflows. No e-mail, access, moderation or publication occurs outside the demo. */
export type Area='references'|'content'|'promotions'|'reviews'|'customers'|'access';
export type WorkflowEntry={id:string;name:string;kind:string;status:string;detail:string;updated:string;history:{date:string;event:string}[]};
type Action={to:string;label:string;reason?:boolean};
type Definition={title:string;subtitle:string;kinds:string[];initial:string;add?:string;status:Record<string,string>;actions:Record<string,Action[]>};
export const areas:Record<Area,Definition>={
 references:{title:'Danh mục & thuộc tính',subtitle:'Quản lý dữ liệu dùng chung trong danh mục sản phẩm.',kinds:['Danh mục','Thuộc tính','Chất liệu','Hoàn thiện','Quy cách đóng gói'],add:'Thêm bản ghi',initial:'active',status:{active:'Đang dùng',inactive:'Ngừng sử dụng'},actions:{active:[{to:'inactive',label:'Ngừng sử dụng'}],inactive:[{to:'active',label:'Kích hoạt lại'}]}},
 promotions:{title:'Khuyến mãi',subtitle:'Mã khuyến mãi và giảm giá tự động.',kinds:['Mã khuyến mãi','Giảm giá tự động'],initial:'draft',add:'Thêm khuyến mãi',status:{draft:'Bản nháp',active:'Đang hoạt động',ended:'Đã kết thúc'},actions:{draft:[{to:'active',label:'Kích hoạt'}],active:[{to:'ended',label:'Kết thúc'}],ended:[]}},
 content:{title:'Kho nội dung',subtitle:'Quản lý bài viết ý tưởng, hướng dẫn và trang biên tập.',kinds:['Bài viết ý tưởng','Hướng dẫn','Trang biên tập'],initial:'draft',add:'Tạo nội dung',status:{draft:'Bản nháp',published:'Đã xuất bản',archived:'Đã lưu trữ'},actions:{draft:[{to:'published',label:'Xuất bản ngay'},{to:'archived',label:'Lưu trữ'}],published:[{to:'draft',label:'Gỡ xuất bản'}],archived:[{to:'draft',label:'Khôi phục bản nháp'}]}},
 reviews:{title:'Kiểm duyệt đánh giá',subtitle:'Duyệt nội dung trước khi xuất hiện trên trang sản phẩm.',kinds:['Đánh giá'],initial:'pending',status:{pending:'Chờ duyệt',published:'Đã đăng',rejected:'Đã từ chối',hidden:'Đã ẩn'},actions:{pending:[{to:'published',label:'Phê duyệt'},{to:'rejected',label:'Từ chối',reason:true}],published:[{to:'hidden',label:'Ẩn đánh giá',reason:true}],hidden:[{to:'published',label:'Hiện lại'}],rejected:[]}},
 customers:{title:'Khách hàng',subtitle:'Tìm khách hàng, xem thông tin và quản lý trạng thái tài khoản.',kinds:['Cá nhân','Doanh nghiệp'],initial:'active',status:{active:'Đang hoạt động',disabled:'Đã vô hiệu hóa'},actions:{active:[{to:'disabled',label:'Vô hiệu hóa',reason:true}],disabled:[{to:'active',label:'Kích hoạt lại'}]}},
 access:{title:'Quyền truy cập quản trị',subtitle:'Xem vai trò và kiểm tra thay đổi quyền trong dữ liệu demo.',kinds:['Quản trị viên'],initial:'operator',status:{owner:'Quản trị',operator:'Vận hành',removed:'Đã thu hồi'},actions:{owner:[{to:'operator',label:'Đổi sang vận hành'},{to:'removed',label:'Thu hồi quyền',reason:true}],operator:[{to:'owner',label:'Cấp vai trò quản trị'},{to:'removed',label:'Thu hồi quyền',reason:true}],removed:[]}}
};
const seeds:Record<Area,[string,string,string,string,string][]>={
 references:[['cat-sofa','Sofa','Danh mục','active','Danh mục sản phẩm'],['mat-oak','Gỗ sồi','Chất liệu','active','Chất liệu dùng chung'],['pack-single','Chiếc','Quy cách đóng gói','active','1 chiếc']],
 promotions:[['welcome','GRIP10','Mã khuyến mãi','draft','Giảm 10% cho sản phẩm được chọn'],['seasonal','Ưu đãi theo danh mục','Giảm giá tự động','draft','Chưa kích hoạt']],
 content:[['small-space','Gợi ý cho không gian nhỏ','Bài viết ý tưởng','published','Sắp xếp khu vực tiếp khách và tận dụng ánh sáng tự nhiên.'],['storage-guide','Hướng dẫn lưu trữ','Hướng dẫn','draft','Lên kế hoạch lưu trữ theo không gian thực tế.'],['seasonal-story','Câu chuyện theo mùa','Trang biên tập','draft','']],
 reviews:[['r-moc','Ghế băng Mộc','Đánh giá','pending','★★★★★ · Màu gỗ phù hợp với không gian.'],['r-noma','Noma Table Lamp','Đánh giá','published','★★★★☆ · Ánh sáng dễ chịu.'],['r-cella','Cella Pendant','Đánh giá','pending','★★★★☆ · Kích thước vừa vặn.']],
 customers:[['linh','Linh','Cá nhân','active','Dữ liệu khách hàng minh họa'],['thao','Thảo','Cá nhân','active','Dữ liệu khách hàng minh họa']],
 access:[['minh','Minh','Quản trị viên','owner','Tài khoản demo giữ quyền quản trị'],['linh','Linh','Quản trị viên','operator','Tài khoản vận hành demo']]
};
type St=Pick<Storage,'getItem'|'setItem'>;
export function makeWorkbench(area:Area,storage?:St) {
 const key='grip.demo.admin.'+area+'.v1',def=areas[area];let rows:WorkflowEntry[]=seeds[area].map(([id,name,kind,status,detail])=>({id,name,kind,status,detail,updated:'',history:[]}));
 const clone=<T>(v:T):T=>structuredClone(v);
 const read=()=>{const raw=storage?.getItem(key);if(raw!==null&&raw!==undefined){const parsed:unknown=JSON.parse(raw);if(!Array.isArray(parsed)||!parsed.every(r=>r&&typeof r.id==='string'&&typeof r.name==='string'&&typeof r.kind==='string'&&typeof r.detail==='string'&&Object.hasOwn(def.status,r.status)&&Array.isArray(r.history)))throw Error('Dữ liệu demo không hợp lệ.');rows=parsed;}return clone(rows);};
 const write=(next:WorkflowEntry[])=>{storage?.setItem(key,JSON.stringify(next));rows=next;};
 return {list:read,save(data:{id?:string;name:string;kind:string;detail:string}){
  const r=read(),current=r.find(o=>o.id===data.id);if(data.id&&!current)throw Error('Bản ghi không còn tồn tại.');
  if(!current&&!def.add)throw Error('Không thể tạo bản ghi tại đây.');
  if(!data.name.trim()||data.name.trim().length>200||!def.kinds.includes(data.kind))throw Error('Kiểm tra tên và loại bản ghi.');
  const at=new Date().toISOString();const row:WorkflowEntry={id:current?.id??crypto.randomUUID(),name:data.name.trim(),kind:data.kind,detail:data.detail.trim(),status:current?.status??def.initial,updated:at,history:[...(current?.history??[]),{date:at,event:current?'Đã lưu thay đổi':'Đã tạo'}]};
  write([row,...r.filter(o=>o.id!==row.id)]);return clone(row);
 },transition(id:string,to:string,reason=''){
  const rows=read(),row=rows.find(x=>x.id===id);if(!row)throw Error('Không tìm thấy bản ghi.');
  const action=def.actions[row.status]?.find(a=>a.to===to);if(!action)throw Error('Không hỗ trợ chuyển trạng thái này.');
  if(action.reason&&!reason.trim())throw Error('Vui lòng nhập lý do.');
  if(area==='access'&&row.status==='owner'&&to!=='owner'&&rows.filter(x=>x.status==='owner').length===1)throw Error('Không thể thay đổi quản trị viên có quyền cao nhất cuối cùng.');
  if(area==='content'&&to==='published'&&!row.detail.trim())throw Error('Bổ sung nội dung trước khi xuất bản.');
  const at=new Date().toISOString();row.status=to;row.updated=at;row.history.push({date:at,event:action.label+(reason.trim()?': '+reason.trim():'')});write(rows);return clone(row);
 }};
}
