#!/usr/bin/env node
// Call a ContentSkills MCP tool over HTTP (for sessions where the contentskills_* tools are not loaded).
//   node scripts/cs.mjs <tool> '<json args>'      e.g. node scripts/cs.mjs contentskills_whoami '{}'
//   node scripts/cs.mjs --list                    list tool names
const URL_ = process.env.CS_MCP || 'http://localhost:4100/mcp';
const H = { 'content-type': 'application/json', accept: 'application/json, text/event-stream' };

async function rpc(body, sid) {
  const r = await fetch(URL_, { method: 'POST', headers: sid ? { ...H, 'mcp-session-id': sid } : H, body: JSON.stringify(body) });
  const text = await r.text();
  const sidOut = r.headers.get('mcp-session-id') || sid;
  if (!text.trim()) return { sid: sidOut, msg: null };
  const json = text.trim().startsWith('{') ? text : text.split('\n').filter(l => l.startsWith('data:')).map(l => l.slice(5)).pop();
  return { sid: sidOut, msg: json ? JSON.parse(json) : null };
}

const [, , tool, argJson = '{}'] = process.argv;
const init = await rpc({ jsonrpc: '2.0', id: 1, method: 'initialize', params: { protocolVersion: '2025-06-18', capabilities: {}, clientInfo: { name: 'cs-cli', version: '1' } } });
const sid = init.sid;
await rpc({ jsonrpc: '2.0', method: 'notifications/initialized' }, sid);
if (tool === '--list') {
  const { msg } = await rpc({ jsonrpc: '2.0', id: 2, method: 'tools/list' }, sid);
  console.log(msg.result.tools.map(t => t.name).join('\n'));
} else {
  const { msg } = await rpc({ jsonrpc: '2.0', id: 2, method: 'tools/call', params: { name: tool, arguments: JSON.parse(argJson) } }, sid);
  if (msg?.error) { console.error(JSON.stringify(msg.error, null, 1)); process.exit(1); }
  const content = msg?.result?.content || [];
  for (const c of content) console.log(c.type === 'text' ? c.text : JSON.stringify(c));
  if (msg?.result?.structuredContent && !content.length) console.log(JSON.stringify(msg.result.structuredContent, null, 1));
  if (msg?.result?.isError) process.exit(1);
}
