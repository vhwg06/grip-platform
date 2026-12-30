import type {Detail,Quote} from './b2b-api';

export interface QuotationIdentity {
 reference:string;
 proposalVersion:number|null;
}

/** Public document provenance uses the exact issued reference. Link only the
 * proposal captured by that quote, never substitute the latest proposal. */
export function quotationIdentity(
 quote:Pick<Quote,'id'|'proposal_id'>,
 proposals:readonly Pick<Detail['proposals'][number],'id'|'version'>[]
):QuotationIdentity|null {
 if(!quote.id.trim())return null;
 const proposal=quote.proposal_id?proposals.find(p=>p.id===quote.proposal_id):undefined;
 const version=proposal?.version;
 return {
  reference:quote.id,
  proposalVersion:typeof version==='number'&&Number.isSafeInteger(version)&&version>0?version:null
 };
}
