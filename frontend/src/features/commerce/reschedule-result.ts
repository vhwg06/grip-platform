import type {FulfillmentView} from './api';

export interface RescheduleWitness {
 readonly groupId:string;
 readonly requestedSlot:string;
 readonly previousVersion:number;
}

/** A successful command acknowledges the write, but its post-commit projection
 * (or a later canonical refresh) may already describe an intervening change. */
export function rescheduleResultNotice(witness:RescheduleWitness|null,view:FulfillmentView|null,refreshRequired:boolean):string {
 if(!witness)return '';
 const group=view?.groups.find(g=>g.id===witness.groupId);
 const matches=!!group&&group.slot===witness.requestedSlot&&group.version>witness.previousVersion&&group.status!=='cancelled';
 if(!matches)return 'Yêu cầu đổi lịch đã được ghi nhận, nhưng chưa xác nhận được ngày đã chọn trong lịch hiện tại. Vui lòng kiểm tra thông tin giao nhận.';
 return refreshRequired?'Máy chủ đã ghi nhận lịch đã chọn. Chưa xác nhận được trạng thái mới nhất.':'Lịch giao nhận đã được cập nhật.';
}
