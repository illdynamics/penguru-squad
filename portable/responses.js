function routeTurn(input, mode) {
  const match=input.match(/^(?:hey\s+)?pen[ -]?guru\b[\s,:-]*(?:(chat(?:bird)?|code(?:bird)?|squad)\b[\s,:-]*)?(.*)$/is);
  const text=match?.[2]||input;
  const forced=match?.[1]?.toLowerCase();
  if(forced)mode=forced==='squad'?'squad':forced.replace(/bird$/,'')+'bird';
  return {text,bird:routeFor(text,mode)==='CODE'?'CodeBird':'ChatBird'};
}
function respond({text,bird}){
  if(bird==='CodeBird')return codeReply(text);
  if(/\b(time|date|today)\b/i.test(text))return new Date().toLocaleString();
  if(/\b(hi|hello|who are you|help)\b/i.test(text))return 'I’m PenGuru. I can route coding requests, show offline examples and tell the time. Select a local model for open-ended conversation.';
  return 'The built-in responder handles a few examples. Try “Python sort” or “JavaScript fetch”, or choose a local model for this question.';
}
