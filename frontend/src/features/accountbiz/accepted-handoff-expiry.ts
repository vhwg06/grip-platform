import type {Detail} from './b2b-api';

type HandoffDetail=Pick<Detail,'request'|'handoff'|'quotations'>;
const nonblank=(value:unknown):value is string=>typeof value==='string'&&value.trim().length>0;
const timestamp=/^(\d{4})-(\d{2})-(\d{2})T(\d{2}):(\d{2}):(\d{2})(?:\.(\d+))?(?:Z|[+-](\d{2}):(\d{2}))$/;
function knownExpiry(value:unknown):number|undefined {
 if(typeof value!=='string')return;
 const match=timestamp.exec(value);if(!match||match[0]!==value)return;
 const [year,month,day,hour,minute,second]=match.slice(1,7).map(Number);
 const leap=year%4===0&&(year%100!==0||year%400===0);
 const days=[31,leap?29:28,31,30,31,30,31,31,30,31,30,31];
 if(month<1||month>12||day<1||day>days[month-1]||hour>23||minute>59||second>59||
  (match[8]!==undefined&&(Number(match[8])>23||Number(match[9])>59)))return;
 const expiry=Date.parse(value);
 if(!Number.isFinite(expiry))return;
 // Date.parse truncates fractional seconds to milliseconds. Round up only
 // a nonzero sub-ms tail so expiry can never be reported early at a tick.
 return expiry+(/[1-9]/.test(match[7]?.slice(3)??'')?1:0);
}

/** An accepted quote stays historical acceptance even after its handoff
 * expires. Identify only the known, unpurchased handoff and actual elapsed
 * validity; do not reinterpret unknown/malformed or other quote states. */
export function acceptedHandoffExpired(detail:HandoffDetail|null,now:number):boolean {
 if(!detail||!Number.isFinite(now))return false;
 const {request,handoff,quotations}=detail;
 if(request?.status!=='accepted'||!nonblank(request.id)||!nonblank(request.business_id)||
  !handoff||!nonblank(handoff.id)||handoff.order_id!==null||
  handoff.request_id!==request.id||handoff.business_id!==request.business_id||
  !nonblank(handoff.quotation_id)||!nonblank(handoff.proposal_id)||
  !Array.isArray(quotations))return false;
 const quote=quotations.at(-1);
 if(!quote||quote.status!=='accepted'||quote.id!==handoff.quotation_id||
  quote.proposal_id!==handoff.proposal_id||quote.business_id!==handoff.business_id||
  !quotations.every(q=>nonblank(q?.id))||new Set(quotations.map(q=>q.id)).size!==quotations.length||
  quotations.filter(q=>q.status==='accepted'||q.status==='issued').length!==1)return false;
 const expires=knownExpiry(quote.valid_until);
 return expires!==undefined&&expires<=now;
}
