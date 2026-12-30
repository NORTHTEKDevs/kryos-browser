const r = await new Promise(d => setTimeout(() => d("slept"), 30)); say("wait " + r);
export {};
