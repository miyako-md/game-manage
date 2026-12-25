/** Tokens of a guide text, with the punctuation that follows a name attached to it. */
export function guideAtoms(tokens){
 const result=[]
 for(const source of tokens){
  const token={...source},previous=result.at(-1)
  if(!token.entity&&previous?.entity){
   const punctuation=token.text.match(/^[，、。；：！？,.;:!?／/＞>]+/)?.[0]
   if(punctuation){previous.trailing=punctuation;token.text=token.text.slice(punctuation.length)}
  }
  if(token.text)result.push(token)
 }
 return result
}
