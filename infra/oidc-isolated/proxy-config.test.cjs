// Static contract checks only: no sockets, process launch, SQL or HTTP client.
const { test } = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const root = path.resolve(__dirname, '../..');
const read = name => fs.readFileSync(path.join(root, name), 'utf8');
const clean = source => source.replace(/#.*$/gm, '');
const server = clean(read('infra/oidc-isolated/nginx.conf.example'));
const upstream = clean(read('infra/oidc-isolated/auth-only-upstream.inc'));
const routes = ['/auth/oidc/google/start', '/auth/oidc/google/callback',
  '/api/v1/auth/readiness', '/api/v1/auth/me', '/api/v1/auth/logout'];

test('exactly the five existing Angular/FastAPI auth paths reach the upstream', () => {
  const locations = [...server.matchAll(/location\s+=\s+(\S+)\s*\{\s*include auth-only-upstream\.inc;\s*\}/g)].map(m => m[1]);
  assert.deepEqual(locations, routes);
  assert.equal([...server.matchAll(/include auth-only-upstream\.inc;/g)].length, 5);
  assert.doesNotMatch(server, /proxy_pass|rewrite|location\s+~/);
  const model = read('frontend/src/app/features/auth/professional-auth.model.ts');
  const adapter = read('frontend/src/app/features/auth/fastapi-professional-auth.service.ts');
  const readiness = read('frontend/src/app/features/auth/fastapi-auth-readiness.service.ts');
  const login = read('backend/app/api/routes/b2b_login.py');
  const auth = read('backend/app/api/routes/b2b_auth.py');
  for (const route of routes.slice(0, 2)) {
    assert.ok(model.includes("'" + route + "'"));
    assert.ok(login.includes("'" + route + "'"));
  }
  for (const route of routes.slice(2)) {
    assert.ok((adapter + readiness).includes("'" + route + "'"));
    assert.ok(auth.includes("'" + route.slice('/api/v1/auth'.length) + "'"));
  }
  assert.ok(auth.includes("prefix='/api/v1/auth'"));
});

test('all other API/auth and diagnostic paths are closed without SPA fallback', () => {
  for (const prefix of ['/api', '/auth', '/__dev']) assert.ok(server.includes(`location ${prefix} { return 404; }`));
  for (const route of ['/health', '/docs', '/openapi.json']) assert.ok(server.includes(`location = ${route} { return 404; }`));
  assert.match(server, /location \/ \{[\s\S]*try_files \$uri \$uri\/ \/index\.html;/);
});

test('only loopback HTTPS with the exact public authority and isolated backend', () => {
  assert.match(server, /listen 127\.0\.0\.1:4443 ssl default_server;/);
  assert.equal([...server.matchAll(/\blisten\b/g)].length, 1);
  assert.ok(server.includes('if ($http_host != "localhost:4443") { return 421; }'));
  assert.match(upstream, /proxy_pass http:\/\/127\.0\.0\.1:8002;/);
  assert.equal([...upstream.matchAll(/proxy_pass\s/g)].length, 1);
  assert.doesNotMatch(upstream + server, /:800[01]\b|:5434\b|industrial_predict_dev|\$http_x_forwarded|\$proxy_add_x_forwarded_for/);
  assert.match(server, /ssl_protocols TLSv1\.2 TLSv1\.3;/);
});

test('header allowlist replaces client forwarding metadata and preserves browser security context', () => {
  assert.match(upstream, /proxy_pass_request_headers off;/);
  const headers = Object.fromEntries([...upstream.matchAll(/proxy_set_header (\S+) ([^;]+);/g)].map(m => [m[1], m[2]]));
  assert.deepEqual(headers, {
    Host: '"localhost:4443"', 'X-Forwarded-Proto': '"https"', 'X-Forwarded-For': '$remote_addr',
    Connection: '""', Accept: '$http_accept', Authorization: '$http_authorization', Cookie: '$http_cookie',
    Origin: '$http_origin', 'Sec-Fetch-Site': '$http_sec_fetch_site', 'Content-Length': '""',
  });
  assert.match(upstream, /proxy_pass_request_body off;/);
  assert.match(upstream, /proxy_next_upstream off;/);
  assert.match(upstream, /proxy_redirect off;/);
  assert.match(upstream, /proxy_cache off;/);
});

test('popup callback retains unsafe-none; SPA opener permits cross-origin Google navigation', () => {
  assert.doesNotMatch(upstream, /Cross-Origin-Opener-Policy|Cross-Origin-Embedder-Policy|proxy_hide_header|proxy_cookie/);
  assert.match(server, /location \/ \{\s*add_header Cross-Origin-Opener-Policy same-origin-allow-popups always;/);
  assert.equal([...server.matchAll(/Cross-Origin-Opener-Policy/g)].length, 1);
  assert.match(server, /access_log off;/);
  assert.match(server, /error_log stderr emerg;/);
});

test('only the explicit build selects isolated deployment and output; serve/defaults are unchanged', () => {
  const targets = JSON.parse(read('frontend/angular.json')).projects['industrial-predict-ui'].architect;
  assert.equal(targets.build.defaultConfiguration, 'production');
  assert.equal(targets.serve.defaultConfiguration, 'development');
  assert.equal(targets.serve.configurations.development.proxyConfig, 'proxy.conf.json');
  assert.equal(targets.serve.configurations['oidc-isolated'], undefined);
  const isolated = targets.build.configurations['oidc-isolated'];
  assert.equal(isolated.outputPath, 'dist/industrial-predict-ui-oidc-isolated');
  assert.deepEqual(isolated.fileReplacements, [{ replace: 'src/app/features/auth/auth-deployment.ts',
    with: 'src/app/features/auth/auth-deployment.oidc-isolated.ts' }]);
  for (const [name, value] of Object.entries(targets.build.configurations)) {
    if (name !== 'oidc-isolated') assert.equal(value.fileReplacements, undefined);
  }
  assert.match(read('frontend/src/app/features/auth/auth-deployment.ts'), /AUTH_DEPLOYMENT: unknown = null;/);
  assert.match(server, /root D:\/projets\/industrial-predict\/frontend\/dist\/industrial-predict-ui-oidc-isolated\/browser;/);
});
