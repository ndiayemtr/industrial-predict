/** Optional offline visual evidence from synthetic TestBed fixtures only. */
interface PreviewFiles {
  readFileSync(path: string, encoding: 'utf8'): string;
  mkdirSync(path: string, options: { recursive: boolean }): unknown;
  writeFileSync(path: string, content: string, encoding: 'utf8'): void;
}
export function captureRbac03Preview(name: string, element: HTMLElement, workspace = false): void {
  const runtime = (globalThis as unknown as { process?: { env?: Record<string, string>;
    getBuiltinModule?(name: string): PreviewFiles } }).process;
  const env = runtime?.env;
  const directory = env?.['RBAC03_UI_PREVIEW_DIR'];
  if (!directory) return;
  if (!/^[a-z0-9-]+$/.test(name)) throw new Error('Invalid preview name');
  const fs = runtime?.getBuiltinModule?.('fs');
  if (!fs) throw new Error('Offline preview writer unavailable');
  const clone = element.cloneNode(true) as HTMLElement;
  clone.querySelectorAll('input, textarea').forEach(control => {
    control.removeAttribute('value');
    if (control.tagName === 'TEXTAREA') control.textContent = '';
  });
  clone.querySelectorAll('form').forEach(form => form.setAttribute('onsubmit', 'return false'));
  const styles = [...document.head.querySelectorAll('style')].map(style => style.textContent ?? '').join('\n');
  const globalCss = env?.['RBAC03_UI_GLOBAL_CSS'];
  const globalStyle = globalCss ? fs.readFileSync(globalCss, 'utf8') : '';
  const body = workspace ? `<div class="shell-layout"><main class="preview-workspace">${clone.outerHTML}</main></div>` : clone.outerHTML;
  const html = `<!doctype html><html lang="fr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
    <title>RBAC-03 — fixture synthétique</title><style>${globalStyle}\n${styles}
    html,body{margin:0;min-width:0}.preview-workspace{padding:24px;background:#f4f6fa}
    @media(max-width:480px){.preview-workspace{padding:16px}}
    </style></head><body class="nb-theme-industrial-predict">${body}<script>
    addEventListener('load',()=>setTimeout(()=>{
      document.documentElement.dataset.uiWidth=String(innerWidth);
      document.documentElement.dataset.uiOverflow=String(document.documentElement.scrollWidth>innerWidth);
      document.documentElement.dataset.uiTableScroll=String([...document.querySelectorAll('.table-scroll')].some(e=>e.scrollWidth>e.clientWidth));
    },100));</script></body></html>`;
  fs.mkdirSync(directory, { recursive: true });
  fs.writeFileSync(directory + '/' + name + '.html', html, 'utf8');
}
