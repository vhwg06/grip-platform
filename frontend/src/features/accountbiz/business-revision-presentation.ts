import type {Detail,Quote} from './b2b-api';

type ProposalIdentity=Pick<Detail['proposals'][number],'id'|'status'>;
type QuoteIdentity=Pick<Quote,'id'|'proposal_id'|'status'>;
type RevisionTarget='proposal'|'quotation'|'unknown';
const nonblank=(id:unknown):id is string=>typeof id==='string'&&id.trim().length>0;
function uniqueIds(rows:readonly {id:string}[]) {
 return rows.every(row=>nonblank(row?.id))&&new Set(rows.map(row=>row.id)).size===rows.length;
}

/** Presentation only: an older issued document is evidence, not the subject
 * of feedback on a newly shared proposal. Never infer the target from the
 * mere presence of a quotation or substitute another proposal's identity. */
export function businessRevisionPresentation(
 status:string,quote:QuoteIdentity|undefined,proposals:readonly ProposalIdentity[],quotes:readonly QuoteIdentity[]
){
 const proposalIdsKnown=uniqueIds(proposals);
 const shared=proposals.filter(p=>p?.status==='shared');
 const proposal=proposalIdsKnown&&shared.length===1?shared[0]:undefined;
 const knownQuoteStatuses=['issued','accepted','superseded','expired','declined'];
 const quoteIdsKnown=uniqueIds(quotes)&&quotes.every(q=>nonblank(q.proposal_id)&&knownQuoteStatuses.includes(q.status));
 const recorded=quotes.at(-1);
 const displayed=quoteIdsKnown&&quote&&recorded&&quote.id===recorded.id&&
  quote.proposal_id===recorded.proposal_id&&quote.status===recorded.status?recorded:undefined;
 const linked=proposalIdsKnown&&displayed?proposals.find(p=>p.id===displayed.proposal_id):undefined;
 const active=quotes.filter(q=>q?.status==='issued'||q?.status==='accepted');
 const currentQuotation=status==='quotation_issued'&&proposal&&displayed&&displayed.status==='issued'&&
  active.length===1&&linked?.id===proposal.id;
 const historical=displayed?.status==='superseded'&&active.length===0&&proposal&&linked&&(
  status==='proposal_shared'&&linked.status==='superseded'&&linked.id!==proposal.id||
  status==='revision_requested'&&(linked.status==='shared'||linked.status==='superseded'));
 const target:RevisionTarget=currentQuotation?'quotation':
  status==='proposal_shared'&&proposal&&(!quote&&!quotes.length||historical)?'proposal':'unknown';
 return {
  target,
  heading:target==='quotation'?'Yêu cầu điều chỉnh báo giá':
   target==='proposal'?'Yêu cầu điều chỉnh phương án':'Yêu cầu điều chỉnh',
  feedback:target==='quotation'?'Phản hồi về báo giá':
   target==='proposal'?'Phản hồi về phương án':'Nội dung điều chỉnh',
  quoteHeading:status==='proposal_shared'&&historical?'Báo giá trước đó':'Báo giá',
  quoteSummary:historical?'Xem báo giá trước đó':
   currentQuotation?'Chi tiết báo giá hiện tại':'Chi tiết báo giá đã ghi nhận'
 };
}
