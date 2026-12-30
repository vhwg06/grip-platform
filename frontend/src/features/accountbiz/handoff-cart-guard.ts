import type {CartLine} from '../commerce/domain';

type CartReplacementLine=Pick<CartLine,'key'|'quantity'|'price'>;
export type HandoffCartGate='ready'|'pending'|'confirm';

/** A replacement confirmation authorizes the exact visible cart contents,
 * not later lines or quantities that arrive while availability is checked. */
export function cartReplacementSnapshot(lines:readonly CartReplacementLine[]):string{
 return JSON.stringify(lines.map(line=>[line.key,line.quantity,line.price]));
}

export function handoffCartGate(
 lines:readonly CartReplacementLine[],unresolvedAdds:number,confirmedSnapshot:string|null
):HandoffCartGate{
 if(unresolvedAdds>0)return 'pending';
 if(lines.length&&confirmedSnapshot!==cartReplacementSnapshot(lines))return 'confirm';
 return 'ready';
}

/** A read belongs to one handoff attempt, even if the route later returns
 * to an identical request/quote identity. */
export function createHandoffAttemptGuard(){
 let currentToken=Symbol();
 return {
  start(){currentToken=Symbol();return currentToken;},
  invalidate(){currentToken=Symbol();},
  current(token:symbol){return token===currentToken;}
 };
}
