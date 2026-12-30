export interface CredentialChangeErrors {current:string;next:string}

/** Match the existing server's String.len() byte bounds, not HTML
 * character/code-unit limits. Never trim, normalize or disclose secrets. */
export function credentialChangeErrors(current:string,next:string):CredentialChangeErrors{
 const encoder=new TextEncoder();
 const currentBytes=encoder.encode(current).byteLength;
 const nextBytes=encoder.encode(next).byteLength;
 return {
  current:!current?'Vui lòng nhập mật khẩu hiện tại.':currentBytes>128?'Mật khẩu hiện tại không được vượt 128 byte.':'',
  next:nextBytes<12||nextBytes>128?'Mật khẩu mới cần từ 12 đến 128 byte.':
   current===next?'Mật khẩu mới phải khác mật khẩu hiện tại.':''
 };
}
