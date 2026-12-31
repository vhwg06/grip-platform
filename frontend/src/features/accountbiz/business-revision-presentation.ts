import type {Detail,Quote} from './b2b-api';

type ProposalIdentity=Pick<Detail['proposals'][number],'id'|'status'>;
type QuoteIdentity=Pick<Quote,'id'|'proposal_id'|'status'>;
type RevisionTarget='proposal'|'quotation'|'unknown';

/** Presentation only: an older issued document is evidence, not the subject
 * of feedback on a newly shared proposal. Never infer the target from the
 * mere presence of a quotation or substitute another proposal's identity. */
export function businessRevisionPresentation(
 status:string,quote:QuoteIdentity|undefined,proposals:readonly ProposalIdentity[]
){
 const shared=proposals.filter(p=>p.status==='shared');
 const proposal=shared.length===1&&shared[0].id.trim()&&
  proposals.filter(p=>p.id===shared[0].id).length===1?shared[0]:undefined;
 const historical=quote?.status==='superseded';
 const currentQuotation=status==='quotation_issued'&&proposal&&quote?.status==='issued'&&
  !!quote.id.trim()&&quote.proposal_id===proposal.id;
 const target:RevisionTarget=currentQuotation?'quotation':
  status==='proposal_shared'&&proposal&&(!quote||historical)?'proposal':'unknown';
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
