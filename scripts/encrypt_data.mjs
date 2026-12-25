#!/usr/bin/env node
// 将 data.json 加密为 data.enc（AES-256-GCM，密钥由密码经 PBKDF2-SHA256 200000 次派生）。
// 用法：node scripts/encrypt_data.mjs
// 密码来源：环境变量 REITS_PW，或仓库根目录 .encrypt_pass 文件（已 gitignore，不入库）。
// 浏览器端用 Web Crypto 以相同参数解密，见 index.html 的 decryptData()。
import { readFileSync, writeFileSync } from 'node:fs';
import { randomBytes, pbkdf2Sync, createCipheriv } from 'node:crypto';
import { fileURLToPath } from 'node:url';
import { dirname, join } from 'node:path';

const root = join(dirname(fileURLToPath(import.meta.url)), '..');
const pw = (process.env.REITS_PW || readFileSync(join(root, '.encrypt_pass'), 'utf8')).trim();
if (!pw) { console.error('密码为空：请设置 REITS_PW 或写入 .encrypt_pass'); process.exit(1); }

const plain = readFileSync(join(root, 'data.json'));
const salt = randomBytes(16);
const iv = randomBytes(12);
const key = pbkdf2Sync(pw, salt, 200000, 32, 'sha256');
const c = createCipheriv('aes-256-gcm', key, iv);
const ct = Buffer.concat([c.update(plain), c.final(), c.getAuthTag()]); // GCM tag 附在密文末尾，与 Web Crypto 约定一致

const payload = {
  v: 1,
  kdf: 'PBKDF2-SHA256',
  iter: 200000,
  salt: salt.toString('base64'),
  iv: iv.toString('base64'),
  ct: ct.toString('base64')
};
writeFileSync(join(root, 'data.enc'), JSON.stringify(payload));
console.log('data.enc 已生成：密文 ' + ct.length + ' 字节（明文 ' + plain.length + ' 字节）');