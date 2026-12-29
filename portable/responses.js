function routeTurn(input, mode) {
  const spoken = /^(?:hey |hi |ok |okay )?p(?:en|eng|ing|ang)/i.test(input) && !input.includes('\n') ? parseVoiceText(input) : null;
  const text = spoken?.hadWake && spoken.rest ? spoken.rest : input;
  return {text,bird:routeFor(text,spoken?.mode || mode)==='CODE'?'CodeBird':'ChatBird'};
}
function respond({text,bird}){
  if(identityQuestion(text))return PENGURU_IDENTITY;
  if(bird==='CodeBird')return codeReply(text);
  if(/\b(time|date|today)\b/i.test(text))return new Date().toLocaleString();
  if(/\b(hi|hello|who are you|help)\b/i.test(text))return 'I’m PenGuru. I can route coding requests, show offline examples and tell the time. Select a local model for open-ended conversation.';
  return 'The built-in responder handles a few examples. Try “Python sort” or “JavaScript fetch”, or choose a local model for this question.';
}
