/** Presentation only: canonical request/proposal/quotation states and consultation channels. */
const states:Record<string,string>={
 submitted:'Đã gửi',consulting:'Đang tư vấn',proposal_shared:'Đã chia sẻ phương án',
 quotation_issued:'Đã phát hành báo giá',revision_requested:'Đã yêu cầu điều chỉnh',
 accepted:'Đã chấp nhận',declined:'Đã từ chối',purchased:'Đã mua',
 draft:'Bản nháp',shared:'Đã chia sẻ',superseded:'Đã thay thế',issued:'Có hiệu lực',expired:'Hết hiệu lực',
 // Legacy local demo projections only.
 contacted:'Đang tư vấn',active:'Đang xử lý',proposed:'Đã có đề xuất',quoted:'Đã phát hành báo giá',
 revision_submitted:'Đã gửi bản sửa',closed:'Đã đóng',completed:'Hoàn tất'
};
const channels:Record<string,string>={async:'Tin nhắn',online:'Trực tuyến',offline:'Trực tiếp'};
export const displayStatus=(value:string):string=>Object.hasOwn(states,value)?states[value]:'Trạng thái chưa xác định';
export const displayChannel=(value:string):string=>Object.hasOwn(channels,value)?channels[value]:'Kênh chưa xác định';
