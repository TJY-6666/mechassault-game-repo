// Offline only. No upload, credentials, account access or task creation.
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { readFile } from 'node:fs/promises';
import { resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const names = ['front.png', 'back.png', 'left.png', 'right.png'];
const defaultInput = fileURLToPath(new URL('../../art/Uller/Hi3D/', import.meta.url));
const digest = data => createHash('sha256').update(data).digest('hex');

export async function prepare(directory = defaultInput) {
  const plan = JSON.parse(await readFile(resolve(directory, 'inputs.json'), 'utf8'));
  const { fields, sha256, estimatedCredits } = plan;
  const form = new FormData();
  for (const [key, value] of Object.entries(fields)) form.set(key, value);
  assert.equal(fields.multi_images_bit, '1111');
  assert.equal(form.has('images') || form.has('multi_images'), false);
  assert.equal(new Set(Object.values(sha256)).size, names.length);
  let dimensions;
  for (const name of names) {
    const data = await readFile(resolve(directory, name));
    assert(data.length > 0 && data.length <= 20_000_000, name + ' 大小超出限制');
    assert.equal(digest(data), sha256[name], name + ' 与已通过的原图不一致');
    assert.equal(data.subarray(0, 8).toString('hex'), '89504e470d0a1a0a');
    assert.equal(data.toString('ascii', 12, 16), 'IHDR');
    const width = data.readUInt32BE(16), height = data.readUInt32BE(20);
    assert(width > 0 && height > 0 && (width === height || (width === 1122 && height === 1402)),
      name + ' 尺寸与已使用的方形或竖版输入不符');
    dimensions ??= [width, height];
    assert.deepEqual([width, height], dimensions, name + ' 与正面图尺寸不一致');
    form.append('multi_images', new Blob([data], { type: 'image/png' }), name);
  }
  // Round trip through an in-memory multipart encoder and parser to catch lost or reordered files.
  const decoded = await new Response(form).formData();
  const files = decoded.getAll('multi_images');
  assert.deepEqual(files.map(file => file.name), names);
  for (const [key, value] of Object.entries(fields)) assert.equal(decoded.get(key), value);
  for (const file of files) assert.equal(digest(Buffer.from(await file.arrayBuffer())), sha256[file.name]);
  return { form, credits: Object.values(estimatedCredits).reduce((sum, n) => sum + n, 0) };
}

if (process.argv[1] && resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const { form, credits } = await prepare(process.argv[2]);
  const files = form.getAll('multi_images');
  console.log(files.map(f => f.name + ' (' + f.size + ' B)').join(' → '));
  console.log(form.get('model'), form.get('resolution'), '本地记录', credits, '积分。已在本地验证四图表单，未提交。');
}
